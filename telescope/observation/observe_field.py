"""Generate the ORION full-field observation viewer data from archived SDSS frames."""
import argparse
import bz2
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import sep
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.visualization import make_lupton_rgb
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
from PIL import Image
from scipy.ndimage import map_coordinates

BANDS = 'ugriz'
MATCH_ARCSEC = 1.5

def read_frame(path):
    raw = path.read_bytes()
    with fits.open(io.BytesIO(bz2.decompress(raw)), memmap=False) as hdus:
        return np.ascontiguousarray(hdus[0].data, dtype=np.float32), WCS(hdus[0].header).celestial, hashlib.sha256(raw).hexdigest()

def align(image, wcs, sky):
    x, y = wcs.world_to_pixel(sky)
    return map_coordinates(image, [y, x], order=1, mode='constant', cval=np.nan)

def match(detections, catalog):
    out = [('No match', None, None)] * len(detections)
    if not detections or not catalog:
        return out
    obs = SkyCoord([d['ra'] for d in detections], [d['dec'] for d in detections], unit='deg')
    ref = SkyCoord([d['ra'] for d in catalog], [d['dec'] for d in catalog], unit='deg')
    from astropy.coordinates import search_around_sky
    import astropy.units as u
    left, right, distance, _ = search_around_sky(obs, ref, MATCH_ARCSEC*u.arcsec)
    n_obs = np.bincount(left, minlength=len(obs))
    n_ref = np.bincount(right, minlength=len(ref))
    for i, j, sep_arcsec in zip(left, right, distance.arcsec):
        status = 'Ambiguous' if n_obs[i] > 1 or n_ref[j] > 1 else 'Matched'
        out[i] = (status, catalog[j] if status == 'Matched' else None,
                  round(float(sep_arcsec), 3) if status == 'Matched' else None)
    return out

def read_catalog(path):
    fields = {}
    with path.open() as f:
        for record in csv.DictReader(line for line in f if not line.startswith('#')):
            rows = {k.lower(): (v or '').strip() for k,v in record.items()}
            obj_id = rows['objid']
            item = fields.setdefault(obj_id, dict(id=obj_id, ra=float(rows['ra']), dec=float(rows['dec']),
                photo={'3':'Galaxy','6':'Star'}.get(rows['photo_type'], 'Other'), spectra=set(), spec_ids=set()))
            if rows['spec_class'] and rows['zwarning'] == '0':
                item['spectra'].add(rows['spec_class'].title())
                item['spec_ids'].add(rows['specobjid'])
    for item in fields.values():
        spectra = sorted(item.pop('spectra'))
        item['spectrum'] = spectra[0] if len(spectra)==1 else 'Conflicting spectra' if spectra else None
        item['spec_ids'] = sorted(item['spec_ids'])
    if not fields:
        raise ValueError('Reference catalog has no rows')
    return list(fields.values())

def shape_guess(ratio, flag):
    if flag or ratio < .7 or 1.15 < ratio < 1.35:
        return 'Unsure'
    return 'Star-like' if ratio <= 1.15 else 'Galaxy-like'

def build(data, out, run, rerun, camcol, field, seeing, catalog_path):
    if not np.isfinite(seeing) or seeing <= 0:
        raise ValueError('Positive r-band seeing required')
    frames = {b: read_frame(data/f'{b}.fits.bz2') for b in BANDS}
    r, ref, _ = frames['r']
    y,x = np.indices(r.shape, dtype=float)
    sky = ref.pixel_to_world(x,y)
    cube = np.stack([r if b == 'r' else align(frames[b][0],frames[b][1],sky) for b in BANDS])
    valid = np.all(np.isfinite(cube), axis=0)
    out.mkdir(parents=True, exist_ok=True)
    cube_header = ref.to_header()
    cube_header['BUNIT'] = 'nanomaggy'
    for i,b in enumerate(BANDS,1): cube_header[f'BAND{i}'] = b
    fits.writeto(out/'aligned-ugriz.fits',cube,cube_header,overwrite=True)
    mask = ~valid
    safe = np.where(mask,0,r).astype(np.float32)
    back = sep.Background(safe,mask=mask)
    objects = sep.extract(safe-back.back(), 5, err=back.rms(), mask=mask, minarea=6)
    scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(ref)))*3600)
    height,width = r.shape
    detections = []
    for o in sorted(objects,key=lambda o: -o['flux']):
        x,y = float(o['x']),float(o['y'])
        if not (12 <= x < width-12 and 12 <= y < height-12) or min(o['a'],o['b']) <= 0:
            continue
        location=ref.pixel_to_world(x,y)
        ratio = 2.355*np.sqrt(float(o['a'])*float(o['b']))*scale/seeing
        detections.append(dict(id=f'ORI-{len(detections)+1:04d}', x=round(x,3),y=round(y,3),ra=round(location.ra.deg,8),
            dec=round(location.dec.deg,8), a=round(float(o['a'])*2.5,3),b=round(float(o['b'])*2.5,3),
            theta=round(float(o['theta']),5), flux=round(float(o['flux']),5),flags=int(o['flag']),
            ratio=round(ratio,3),guess=shape_guess(ratio,int(o['flag']))))
    catalog = read_catalog(catalog_path)
    for d, (status, item, distance) in zip(detections, match(detections,catalog)):
        d.update(match=status, reference=item, separation=distance)
        spec = item and item['spectrum']
        d['outcome'] = ('Agrees' if d['guess'] == spec+'-like' else 'Disagrees') if spec in ('Star','Galaxy') and d['guess'] != 'Unsure' else 'Unverified'
    # Composite maps i, r, g to display red, green, blue. Preserve FITS row order in PNG and coordinates.
    rgb = make_lupton_rgb(*(np.where(valid, cube[i],0) for i in (3,2,1)), stretch=.4, Q=8)
    rgb[~valid] = 0
    Image.fromarray(rgb).save(out/'field.webp',quality=91)
    stem = f'{run:06d}-{camcol}-{field:04d}'
    base = f'https://data.sdss.org/sas/dr17/eboss/photoObj/frames/{rerun}/{run}/{camcol}'
    bundle = dict(width=width,height=height,field=f'{run} / {camcol} / {field}',seeing=seeing,
        valid_fraction=round(float(valid.mean()),5),match_radius=MATCH_ARCSEC,
        source_urls={b: f'{base}/frame-{b}-{stem}.fits.bz2' for b in BANDS},
        sha256={b: frames[b][2] for b in BANDS},catalog_sha256=hashlib.sha256(catalog_path.read_bytes()).hexdigest(),
        catalog_count=len(catalog),detections=detections)
    (out/'field.js').write_text('globalThis.ORION_FIELD='+json.dumps(bundle,allow_nan=False,separators=(',',':'))+';\n')
    with (out/'catalog.csv').open('w',newline='') as f:
        keys=['id','x','y','ra','dec','a','b','theta','flux','flags','ratio','guess','match','separation','outcome']
        extra=['catalog_id','catalog_photo_type','catalog_spectrum','spec_ids']
        writer=csv.DictWriter(f,fieldnames=keys+extra)
        writer.writeheader()
        for d in detections:
            ref_row=d['reference'] or {}
            writer.writerow({**{k:d[k] for k in keys},**dict(zip(extra,[ref_row.get('id'),ref_row.get('photo'),ref_row.get('spectrum'),';'.join(ref_row.get('spec_ids',[]))]))})
    print(json.dumps(dict(detections=len(detections), matched=sum(d['match']=='Matched' for d in detections), spectra=sum(d['reference'] is not None and d['reference']['spectrum'] in ('Star','Galaxy') for d in detections),
        agrees=sum(d['outcome']=='Agrees' for d in detections), disagrees=sum(d['outcome']=='Disagrees' for d in detections),ambiguous=sum(d['match']=='Ambiguous' for d in detections),
        valid_fraction=bundle['valid_fraction'])))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,required=True)
    p.add_argument('--catalog',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    for key in ('run','rerun','camcol','field'): p.add_argument('--'+key,type=int,required=True)
    p.add_argument('--seeing',type=float,required=True)
    build(**{('catalog_path' if key=='catalog' else key):val for key,val in vars(p.parse_args()).items()})
