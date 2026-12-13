"""Make a small, WCS-preserving real SDSS sample for the upload browser."""
from pathlib import Path
import argparse
from astropy.io import fits
from astropy.wcs import WCS

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('cube',type=Path)
p.add_argument('dest',type=Path)
a=p.parse_args()
y0,y1,x0,x1=370,750,500,1020
with fits.open(a.cube) as f:
    h=f[0].header
    w=WCS(h).celestial.slice((slice(y0,y1),slice(x0,x1))).to_header()
    for key in ('BUNIT','BAND1','BAND2','BAND3','BAND4','BAND5'):
        w[key]=h[key]
    # Source fields are intentionally not combined in this cutout.
    w['ORNSRC']='SDSS DR17 2662/301/1/114'
    fits.writeto(a.dest,f[0].data[:,y0:y1,x0:x1],w,overwrite=True,checksum=True)
