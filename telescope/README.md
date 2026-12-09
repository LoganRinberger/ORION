# ORION Telescope

A software telescope that replays a **real archived FITS exposure** as a simulated capture, then extracts candidate sources. It does not control a telescope and does not invent pixels, measurements, or astronomical names. The original satellite telemetry demo is separate.

## Try it

Python 3.11 or later. An ordinary browser is enough to open an already generated `viewer.html`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples.py horsehead m67 spitzer --out output
python -m unittest -v
```

Windows PowerShell: use `py -m venv .venv`, then `& .\.venv\Scripts\python.exe -m pip install -r requirements.txt` and the same executable for the remaining commands. `examples.py` fetches the examples one at a time and caches the inputs locally. No archive login is needed.

Process your own images:

```sh
python observe.py exposure.fits --out output/my-target --title "My target"
python observe.py exposure.fits --hdu 1 --sigma 6 --minarea 8 --out output/strict
```

The default is 5× local background RMS and six connected pixels; lower thresholds can reveal fainter signals and increase false positives. The CLI selects a 2-D SCI extension when possible or the first 2-D image otherwise; choose another extension with `--hdu`. It does not combine filters or reconstruct cubes.

## Outputs

- **capture.fits**: unchanged FITS replay input (or `capture.fits.gz` for a gzip-compressed input).
- **viewer.html**: standalone, with clickable outlines, source chooser, optional labels for every candidate and CSV export. It does not phone home.
- **annotated.png**: static quicklook with all outlines and selected labels. Aqua means no SEP flags; amber means one or more SEP measurement flags and warrants review.
- **catalog.csv**: per-image ORI IDs ranked by measured background-subtracted flux; zero-based x/y pixel centers (x right, y up in the display), ellipse measurements, ICRS RA/Dec in degrees where valid WCS exists, native-unit flux/peak and SEP flags. A blank sky coordinate means unavailable, not zero.
- **observation.json**: source URL, input SHA-256, HDU, image shape, thresholds and counts.

Astropy reads the FITS data and WCS. SEP estimates spatially varying background and noise, then extracts and deblends sources. Outlines are approximate moment ellipses (semiaxes 2.5× the catalog a/b), not pixel segmentation boundaries. Image stretching only affects display, not detection or measurements. Integrated flux is a sum of background-subtracted image samples over the detection footprint, not calibrated aperture photometry or a magnitude. IDs are temporary names within each run, not Gaia or SIMBAD IDs.

This is a **candidate catalog**, not an inventory of every object. Bright diffuse nebulae, saturated stars, blends, edges, artifacts and faint sources are hard cases. A measurement with no flags can still be a false positive. Name matching is a separate step requiring suitable WCS and a reference catalog; ORION does not assume that a nearby catalog entry is the same object. Roman commissioning science files distributed as ASDF are not supported by this FITS-only release.

## Public inputs and credits

- **Horsehead field:** [STScI/MAST Digitized Sky Survey](https://archive.stsci.edu/dss/), DSS2 Red, 12 arcmin square cutout centered at J2000 05h41m00s, −02°27′45″. The Digitized Sky Surveys were produced at the Space Telescope Science Institute under U.S. government grant NAG W-2166; photographic plates came from the Palomar and UK Schmidt telescopes.
- **M67:** [Photutils star-image example](https://docs.astropy.org/projects/photutils/en/stable/api/photutils.datasets.load_star_image.html), digitized POSS-I red plate of M67.
- **Spitzer:** [Photutils 4.5 μm Spitzer example](https://docs.astropy.org/projects/photutils/en/stable/api/photutils.datasets.load_spitzer_image.html), a real space-telescope image from the example repository.

All files are downloaded separately by the example runner. The code repository does not contain the archive images.

## Spitzer position cross-check

Download the [Photutils Spitzer reference table](https://raw.githubusercontent.com/astropy/photutils-datasets/main/data/spitzer_example_catalog.xml), then compare the two catalogs:

```sh
python compare_spitzer.py output/spitzer/catalog.csv spitzer_example_catalog.xml --out output/spitzer
```

The default matches mutual nearest sky positions within 1.5 arcseconds, and records the separation and reference table row. This is a positional sanity check against a catalog from the same exposure, not an estimate of purity or completeness. Unmatched candidates are not necessarily false, and a match is not a confirmed object name.

## Neural classifier lab

The optional [classifier](classifier/README.md) runs on its verified SDSS cutout format. It does not alter the FITS source catalog or assign labels to the DSS / Spitzer examples.
