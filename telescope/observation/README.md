# ORION sky-field pilot

SDSS run 752, rerun 301, camcol 5, field 482. Build with Python 3.12.
From this directory:

```sh
python -m pip install -r requirements.txt
python fetch.py
python -m unittest -v
python observe_field.py --data inputs --catalog inputs/reference.csv --out output --run 752 --rerun 301 --camcol 5 --field 482 --seeing 1.960619
```

Build the normal dashboard from the repo root first (`python dashboard/build.py`).
Then from the root run `python telescope/observation/assemble.py telescope/observation/output dashboard/dist`.
Serve `dashboard/dist` as instructed in the dashboard README.

The five calibrated archive FITS planes (nanomaggies) are aligned to the r-band WCS;
the other bands use bilinear resampling. The derived cube is a quicklook/model input
candidate, not for precision photometry. Native r-band pixels are used for SEP
source detection and the approximate 2.5-sigma elliptical outlines. Image row order
is preserved for the preview and zero-based pixel coordinates. The i/r/g composite
is for display only. Catalog associations require exactly one candidate in each
direction within 1.5 arcsec; those associations are not named-object identifications.
Catalog source IDs are retained as strings, not floating-point numbers.

The baseline compares geometric-mean apparent FWHM to SDSS field seeing (1.960619
arcsec). At <= 1.15 it assigns star-like, at >= 1.35 galaxy-like, otherwise unsure.
Flagged or unusually small detections also abstain. The shape guess is independent
of the catalog match. Star and galaxy spectrum classes with zWarning = 0 are used
for comparison; imaging classifications, ambiguous matches, and missing or
conflicting spectra do not count as verification. No CNN inference or training is
done on this field.

Pilot: 251 detections, 212 unique catalog matches, 50 matched STAR/GALAXY spectra.
Shape guesses: 19 agree, 17 disagree and 14 abstain on those 50. The spectroscopic
subset is selected; these counts are not full-field accuracy. The uncompressed
aligned FITS cube is written locally; the Site only serves a color preview, the
interactive catalog, and the CSV. `field.js` carries archival URLs and hashes.
