# ORION mission dashboard

One page with **Satellite Telemetry** (the 15-second replay with a solar fault at T+7 s)
and **Galaxy/Star Identifier** (the existing five-band SDSS demo model). Switching
tabs keeps the current view state. No model retraining is part of this dashboard.

From the repository root (Python 3.11+):

```sh
python -m pip install -r telescope/classifier/requirements.txt
cd telescope/classifier
python fetch_demo.py
cd ../..
python dashboard/build.py
python -m http.server --directory dashboard/dist 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/. Generated output is ignored by Git. See the
[classifier notes](../telescope/classifier/README.md) for input limits and test details.
