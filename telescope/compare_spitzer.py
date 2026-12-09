"""Compare ORION centroids with the Photutils reference for this Spitzer exposure."""
import argparse
import csv
import json
from pathlib import Path

from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.table import Table
import numpy as np


def compare(detections, reference, radius):
    d, a = detections.match_to_catalog_sky(reference)[:2]
    reverse = reference.match_to_catalog_sky(detections)[0]
    return [(i, int(j), round(float(a[i].arcsec), 4)) for i, j in enumerate(d)
            if reverse[j] == i and a[i] <= radius * u.arcsec]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalog", type=Path)
    p.add_argument("reference", type=Path)
    p.add_argument("--radius", type=float, default=1.5, help="Maximum separation in arcseconds")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if not 0 < args.radius < float("inf"):
        p.error("radius must be finite and positive")
    with args.catalog.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["ra_icrs_deg"] and r["dec_icrs_deg"]]
    ref = Table.read(args.reference, format="votable")
    if not rows or not len(ref):
        p.error("Both catalogs must contain sky coordinates")
    det = SkyCoord([float(r["ra_icrs_deg"]) for r in rows] * u.deg,
                   [float(r["dec_icrs_deg"]) for r in rows] * u.deg, frame="icrs")
    cat = SkyCoord(l=ref["l"].quantity, b=ref["b"].quantity, frame="galactic").icrs
    matches = compare(det, cat, args.radius)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "reference-matches.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["orion_id", "reference_row_1_based", "separation_arcsec"])
        writer.writerows((rows[i]["id"], j + 1, sep) for i, j, sep in matches)
    summary = dict(matched=len(matches), detections=len(rows), reference_rows=len(ref),
                   radius_arcsec=args.radius,
                   median_separation_arcsec=float(np.median([x[2] for x in matches])) if matches else None,
                   method="Mutual nearest sky positions. Reference row is not an astronomical object name.")
    (args.out / "reference-validation.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
