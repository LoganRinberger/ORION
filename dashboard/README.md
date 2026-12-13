# Build the ORION dashboard

Use Python 3.12+ and follow the [repository quick start](../README.md#full-dashboard).
`python dashboard/build_full.py` builds **Sky Observation**, **Galaxy/Star Identifier**,
and **Simulator** into `dashboard/dist`. It fetches checksum-pinned public input
files, runs the saved models’ build steps, generates the SDSS field and sample,
and installs the browser-local upload inspector. Generated fields, raw download
caches and the final dashboard build are ignored by Git.

Run `python -m http.server 8000 --bind 127.0.0.1 --directory dashboard/dist`
from the repository root to use the result at http://127.0.0.1:8000/.

For a smaller build with just the telemetry replay and the original SDSS demo,
run `python fetch_demo.py` from `telescope/classifier`, then
`python dashboard/build.py` from the root. For Simulator only, open the
checked-in `orion-replay.html` directly.
