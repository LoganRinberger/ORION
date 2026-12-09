# ORION · Experimental image classifier

This prototype uses a small convolutional neural network to classify the **central source in a five-band SDSS cutout** as star or galaxy. The score gate can return **unsure**; it is not a calibrated probability or an out-of-distribution detector. It is not integrated into the ORION FITS viewer and should not be used to label the DSS plates or Spitzer infrared images from the telescope demo.

## Reproduce

```sh
python -m pip install -r requirements.txt
python fetch_demo.py
python classifier.py train
python classifier.py predict data/sdss_test_images.npy
python -m unittest -v
```

The demo array downloader pins the source revision and verifies hashes. The model trains on 80 cutouts, chooses its checkpoint on 20 different cutouts, and evaluates once on the authors' separate 20-cutout sample. Exact image duplicates were checked; the demo does not supply object IDs or sky-region metadata, so spatial independence cannot be verified. The crop normalization uses only the input image, not dataset-wide statistics. Training balances the two classes by resampling only from the training split.

## Result

The model's top guess matched **18/20** reference labels (14/15 galaxies, 4/5 stars) versus **15/20** for always predicting the training majority class. The preset score gate of 0.80 abstained on two examples. It still made both mistakes above the threshold, one at roughly 0.998. This is a smoke test, not a performance claim for other observations.

`results/weights.npz` holds learned numeric arrays, `results/metrics.json` holds split and evaluation details, and `results/predictions.csv` lists each held-out example. The inputs are upstream 5×48×48 SDSS luptitude cutouts (u, g, r, i, z), not raw 2-D FITS pixels. The grader uses -1=galaxy and +1=star, following the authors' SDSS integrated notebook for the named arrays; some other legacy notebooks invert the convention for their result sets. Verify against independent object IDs before deploying physical class labels.

Data and attribution: Edward J. Kim and Robert J. Brunner, [Star–galaxy classification using deep convolutional neural networks](https://doi.org/10.1093/mnras/stw2672), [public demonstration repository](https://github.com/edwardjkim/dl4astro/tree/93a89424d0c1139926157c5270a915160a3807cb). This is a new small model trained on the authors' demo inputs, not the paper's model or full data.

## What would make it ready for the telescope?

Train on catalog-labeled sources from compatible instruments and bandpasses, reserve whole sky fields for testing, and measure errors for blends, faint objects and artifacts. Only then attach predictions beside ORION's detection IDs. Quasars, nebulae, artifacts and named object identification are not part of this two-class experiment.
