# ORION browser FITS analysis pilot

In **Sky Observation**, choose a file or click **Try an SDSS sample**. The browser
runs a connected-pixel detector and marks the brightest up to 200 detections.
It never posts a selected FITS file to a server. The uncompressed cap is 64 MiB
and axes are bounded. Standard 2-D image HDUs get outlines only. The lightweight
shape/color classifier accepts aligned SDSS-format five-plane cubes in nanomaggies
with BAND1…5 = u,g,r,i,z. The header check does not prove the data are correctly
calibrated or aligned. Scores are not calibrated probabilities and are not safe
to interpret as likelihoods on other cameras, processing pipelines, or targets.
This is separate from the existing 20-cutout neural-network demo.

## Reproduce and test

From this directory, provide two `observe_field.py` outputs (aligned-ugriz.fits
and catalog.csv in each directory). Train uses SDSS DR17 run 752/rerun 301/
camcol 5/field 482; comparison uses 2662/301/1/114. The observation README
documents the first field. For the second use the same SDSS frame paths and SQL,
substituting the second field's IDs and r-band seeing 1.074291 arcsec. Do not
run the demo's luptitude model on these flux images.

```sh
python -m pip install astropy numpy scikit-learn
python train_upload.py /path/to/pilot-output /path/to/scout-output --out .
python make_sample.py /path/to/scout-output/aligned-ugriz.fits upload-example.fits
node --test test-upload.js
# After running the dashboard build and the sky observation assembler:
python install_upload.py /path/to/dashboard/dist upload-example.fits
```

The model is regularized logistic regression over two r-band shape features
and four flux ratios. Training used 32 eligible matches from 50 spectrum-labeled
detections on the pilot field. On the separate scout field it scored 33 of 40
spectrum-labeled detections (seven had no browser detection), giving 27/33 top
guesses correct, including 23/23 stars and 4/10 galaxies. Three abstained at the
0.70 score threshold. SDSS imaging types agreed with 33/33 spectra on the same
33 scored detections. This is a two-field exploratory check, not a scientific
accuracy claim; the test field is now inspected and should not be reused for
final testing.

The calculator takes a measured z or same-unit rest/observed wavelengths for
an independently identified galaxy. It reports comoving distance and lookback
time in flat ΛCDM, not an object's age. It omits distances for blueshifts and
small positive shifts where local motion can dominate. A spectral model was
not trained: an image does not contain measured redshift, and SDSS fits its
spectral class and redshift jointly. Future spectral evaluation needs independently
held-out spectra and template/line quality checks.
