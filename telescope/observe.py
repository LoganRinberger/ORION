"""Replay an archived FITS exposure through a local telescope pipeline."""
import argparse
import base64
import csv
import hashlib
import html
from io import BytesIO
import json
from pathlib import Path
import shutil

from astropy.io import fits
from astropy.wcs import WCS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np
from PIL import Image
import sep

COLS = "id x_px y_px ra_icrs_deg dec_icrs_deg a_px b_px theta_deg footprint_px flux_native peak_native sep_flags".split()


def read_frame(path, hdu=None):
    with fits.open(path, memmap=False) as hdus:
        candidates = [(i, hdus[i]) for i in range(len(hdus)) if hdu is None or hdu == i]
        candidates.sort(key=lambda p: (p[1].name.upper() != "SCI", p[0]))
        for i, item in candidates:
            if not isinstance(item, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU)):
                continue
            if item.data is not None and item.data.ndim == 2:
                return np.array(item.data, dtype=np.float32, order="C", copy=True), item.header.copy(), i
    raise ValueError("No 2-D image in the selected HDU(s). A cube needs a plane extracted first.")


def locate(data, header, sigma=5, minarea=6):
    mask = ~np.isfinite(data)
    if mask.all():
        raise ValueError("Image contains no finite pixels.")
    work = np.ascontiguousarray(np.where(mask, 0, data), dtype=np.float32)
    bg = sep.Background(work, mask=mask)
    rms = bg.rms()
    good = rms[np.isfinite(rms) & (rms > 0)]
    if not good.size:
        return [], float(bg.globalback), float(bg.globalrms)
    rms = np.ascontiguousarray(np.where(np.isfinite(rms) & (rms > 0), rms, np.median(good)))
    objs = sep.extract(work - bg.back(), sigma, err=rms, mask=mask,
                       minarea=minarea, deblend_nthresh=32, deblend_cont=0.005)
    objs = sorted((o for o in objs if all(np.isfinite(o[k]) for k in
                  ("x", "y", "a", "b", "theta", "flux", "peak")) and o["a"] > 0 and o["b"] > 0),
                  key=lambda o: (-o["flux"], o["y"], o["x"]))
    coords = [(None, None)] * len(objs)
    if objs:
        try:
            wcs = WCS(header)
            if wcs.has_celestial:
                sky = wcs.celestial.pixel_to_world([o["x"] for o in objs], [o["y"] for o in objs]).icrs
                coords = [(round(float(ra), 8), round(float(dec), 8)) if np.isfinite(ra + dec)
                          else (None, None) for ra, dec in zip(sky.ra.deg, sky.dec.deg)]
        except (ValueError, AttributeError, RuntimeError):
            pass
    rows = [dict(zip(COLS, (f"ORI-{i:04d}", round(float(o["x"]), 3), round(float(o["y"]), 3),
                           ra, dec, round(float(o["a"]), 3), round(float(o["b"]), 3),
                           round(float(np.degrees(o["theta"])), 3), int(o["npix"]),
                           round(float(o["flux"]), 5), round(float(o["peak"]), 5), int(o["flag"]))))
            for i, (o, (ra, dec)) in enumerate(zip(objs, coords), 1)]
    return rows, float(bg.globalback), float(bg.globalrms)


def display_pixels(data):
    finite = data[np.isfinite(data)]
    lo, hi = np.percentile(finite, [5, 99.7])
    if hi <= lo:
        hi = lo + 1
    unit = np.clip(np.nan_to_num((data - lo) / (hi - lo), nan=0, neginf=0, posinf=1), 0, 1)
    return np.round(255 * np.arcsinh(8 * unit) / np.arcsinh(8)).astype("uint8")


def plot(data, rows, out, title, label_limit):
    fig, ax = plt.subplots(figsize=(8, 8), facecolor="#091422")
    ax.imshow(data, origin="lower", cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    for i, row in enumerate(rows):
        x, y = row["x_px"], row["y_px"]
        flagged = row["sep_flags"] != 0
        color = "#ffb76d" if flagged else "#5df0d1"
        ax.add_patch(Ellipse((x, y), 5 * row["a_px"], 5 * row["b_px"],
                            angle=row["theta_deg"], edgecolor=color, facecolor="none",
                            lw=0.75, alpha=0.9, clip_on=True))
        if i < label_limit and 0.035 * data.shape[0] < y < 0.965 * data.shape[0]:
            ax.annotate(row["id"], (x, y), xytext=(4, 5 if i % 2 else -7),
                        textcoords="offset points", fontsize=5.6, color=color, clip_on=True,
                        bbox={"facecolor": "#091422", "alpha": 0.78, "pad": 0.9, "edgecolor": "none"})
    fig.suptitle("ORION  /  " + title, color="white", fontsize=17, y=.98)
    ax.set_title(f"{len(rows)} candidate sources  •  Aqua: unflagged  •  Amber: review",
                 color="#aabfce", fontsize=9, pad=8)
    ax.set_axis_off()
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(out, dpi=145, facecolor=fig.get_facecolor())
    plt.close(fig)


def report(data, rows, output, title, summary):
    height, width = data.shape
    buf = BytesIO()
    Image.fromarray(data[::-1]).save(buf, format="PNG", optimize=True)
    uri = base64.b64encode(buf.getvalue()).decode("ascii")
    ellipses, labels, opts = [], [], []
    for row in rows:
        x, y = row["x_px"] + .5, height - row["y_px"] - .5
        ident = row["id"]
        ellipses.append(f'<ellipse id="{ident}" class="{"flag" if row["sep_flags"] else "ok"}" '
                        f'cx="{x}" cy="{y}" rx="{2.5*row["a_px"]}" ry="{2.5*row["b_px"]}" '
                        f'transform="rotate({-row["theta_deg"]} {x} {y})"><title>{ident}</title></ellipse>')
        labels.append(f'<text x="{x+3}" y="{y-3}">{ident}</text>')
        opts.append(f'<option value="{ident}">{ident}</option>')
    payload = json.dumps(rows, allow_nan=False)
    output.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ORION | {html.escape(title)}</title>
<style>
*{{box-sizing:border-box}}body{{margin:auto;max-width:1080px;padding:clamp(14px,4vw,36px);background:#091422;color:#f0f6ff;font:1rem/1.55 system-ui}}
h1{{font-size:clamp(2rem,6vw,3.5rem);margin:0;line-height:1.15}}p{{color:#b5c9da}}.tag{{color:#5df0d1;letter-spacing:.15em;font-weight:bold}}
.controls{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;background:#102034;padding:12px;border-radius:10px}}
select,button{{font:inherit;background:#182e43;color:white;border:1px solid #64819a;border-radius:5px;padding:6px}}svg{{display:block;width:100%;height:auto;margin-top:14px;background:black}}
ellipse{{fill:none;stroke:#5df0d1;stroke-width:1.2;vector-effect:non-scaling-stroke;cursor:pointer;pointer-events:stroke}}
ellipse.flag{{stroke:#ffb76d}}ellipse.sel{{stroke:white;stroke-width:3}}
text{{fill:white;font:bold 9px system-ui;paint-order:stroke;stroke:#091422;stroke-width:2;pointer-events:none}}
#detail{{min-height:2.8em}}a{{color:#74e7dc}}
</style><main><div class="tag">ORION / ARCHIVE CAPTURE</div><h1>{html.escape(title)}</h1>
<p>{len(rows)} candidates • {width} × {height} pixels • Detection threshold {summary['sigma']:g}× local background RMS</p>
<div class="controls"><label for="source">Source</label><select id="source"><option value="">Select an ID</option>{''.join(opts)}</select>
<label><input id="toggle" type="checkbox"> Show all labels</label><label><input id="outline" type="checkbox" checked> Show outlines</label>
<button type="button" id="csv">Download CSV</button></div>
<p id="detail" aria-live="polite">Tap an outline or select a source ID. Amber means the detection has a measurement flag.</p>
<svg viewBox="0 0 {width} {height}" aria-label="FITS image with source outlines">
<image href="data:image/png;base64,{uri}" width="{width}" height="{height}"/>
<g id="ellipses">{''.join(ellipses)}</g><g id="labels" style="display:none">{''.join(labels)}</g>
</svg><p>Ellipses show approximate source footprints, not confirmed object boundaries. IDs are local to this image, not names from an astronomical catalog.</p>
</main><script type="application/json" id="catalog">{payload}</script>
<script>
const el=id=>document.getElementById(id);
const rows=JSON.parse(el('catalog').textContent), map=new Map(rows.map(r=>[r.id,r]));
let active=null;
function choose(id) {{
 if(active)active.classList.remove('sel');
 const r=map.get(id); if(!r){{el('detail').textContent='Choose a source to see its measurements.';return;}}
 active=el(id);active.classList.add('sel');el('source').value=id;
 const sky=r.ra_icrs_deg===null?'Sky coordinates unavailable':('RA '+r.ra_icrs_deg+'°, Dec '+r.dec_icrs_deg+'° (ICRS)');
 el('detail').textContent=id+' | x '+r.x_px+', y '+r.y_px+' px | '+sky+' | flux '+r.flux_native+' (native image units) | flags '+r.sep_flags;
}}
el('source').onchange=e=>choose(e.target.value);
el('ellipses').onclick=e=>{{if(map.has(e.target.id))choose(e.target.id);}};
el('toggle').onchange=e=>el('labels').style.display=e.target.checked?'':'none';
el('outline').onchange=e=>el('ellipses').style.display=e.target.checked?'':'none';
el('csv').onclick=()=>{{
 const columns={json.dumps(COLS)};
 const csv=columns.join(',')+'\\n'+rows.map(r=>columns.map(c=>r[c]??'').join(',')).join('\\n')+'\\n';
 const url=URL.createObjectURL(new Blob([csv],{{type:'text/csv'}}));
 const link=document.createElement('a');link.href=url;link.download='catalog.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}};
</script></html>""", encoding="utf-8")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def observe(source, out, hdu, sigma, minarea, title, source_url, labels):
    source = source.resolve()
    data, header, index = read_frame(source, hdu)
    rows, background, rms = locate(data, header, sigma, minarea)
    out.mkdir(parents=True, exist_ok=True)
    frame = out / ("capture.fits.gz" if source.name.lower().endswith(".gz") else "capture.fits")
    if source != frame.resolve():
        shutil.copyfile(source, frame)
    summary = dict(mode="simulated capture of archived exposure", input=source.name,
                   source_url=source_url, captured_file=frame.name, sha256=digest(frame),
                   hdu=index, shape=list(data.shape), sigma=sigma, minarea=minarea,
                   candidates=len(rows), flagged=sum(bool(r["sep_flags"]) for r in rows),
                   with_icrs=sum(r["ra_icrs_deg"] is not None for r in rows),
                   image_bunit=header.get("BUNIT") or None,
                   telescope=header.get("TELESCOP"), instrument=header.get("INSTRUME"),
                   object=header.get("OBJECT"), exposure_s=header.get("EXPTIME"),
                   global_background=background, global_background_rms=rms)
    with (out / "catalog.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLS)
        writer.writeheader()
        writer.writerows(rows)
    (out / "observation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    display = display_pixels(data)
    plot(display, rows, out / "annotated.png", title, labels)
    report(display, rows, out / "viewer.html", title, summary)
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fits", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--hdu", type=int, help="Zero-based image HDU; defaults to a 2-D SCI image or first 2-D image")
    ap.add_argument("--sigma", type=float, default=5.0)
    ap.add_argument("--minarea", type=int, default=6)
    ap.add_argument("--labels", type=int, default=18, help="Maximum printed labels; all candidates have IDs in the viewer")
    ap.add_argument("--title")
    ap.add_argument("--source-url")
    args = ap.parse_args()
    if not np.isfinite(args.sigma) or args.sigma <= 0 or args.minarea < 1 or args.labels < 0:
        ap.error("sigma and minarea must be positive; labels must be nonnegative")
    try:
        result = observe(args.fits, args.out, args.hdu, args.sigma, args.minarea,
                         args.title or args.fits.stem, args.source_url, args.labels)
    except (ValueError, OSError) as e:
        ap.error(str(e))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
