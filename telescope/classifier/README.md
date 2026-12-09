# ORION Telescope Lab

Open `viewer/dist/index.html` from the offline bundle to run the classifier locally without Python or internet. Try **Wrong guesses**, **Unsure only**, the band selector and **Reveal reference label**. The learned scores are computed in JavaScript and agree with the Python model on the shipped examples, not read out of the CSV.

## Train, rebuild and run the FITS adapter

From the classifier directory, run:

```sh
python -m pip install -r requirements.txt
python fetch_demo.py
python -m unittest -v
python viewer/build.py .
python fits_inference.py capture --sample 3 --out sample.fits
python fits_inference.py classify sample.fits
```

To retrain, run `python classifier.py train` before rebuilding. After rebuilding, open `viewer/dist/index.html`. `SDSS-demo-capture.fits` in the downloadable bundle is a simulated capture of the fourth held-out archive cutout. Its five archived planes are preserved; the FITS header has provenance and format metadata, not the reference class.

The model accepts centered, 48×48, five-band SDSS luptitude cutouts from the pinned Kim & Brunner demonstration, not arbitrary raw FITS files. The capture adapter records a specific format contract, and the prediction command refuses unrelated files. This is not independent validation on unseen sky fields; object IDs are absent from the teaching data. The score gate does not certify accuracy and does not detect all out-of-domain cases. Keep output separate from confirmed catalog names.

Data source and protocol details: [Kim & Brunner SDSS demo](https://github.com/edwardjkim/dl4astro). See MODEL-NOTES.md for the original training run and label caveats.
