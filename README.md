# ORION

ORION is a browser-based astronomy and spacecraft simulation project. It pairs **real telescope imagery** with a **synthetic spacecraft mission**. Start with an archived sky field, inspect a FITS image of your own, or take the controls when a simulated solar array fails.

| Tab | What you can do |
| --- | --- |
| **Sky Observation** | Explore a color preview of five aligned Sloan Digital Sky Survey (SDSS) images. Select a source to see its outline, close-up, sky coordinates, and any unique catalog match. Filter disagreements and export a CSV. Open a new FITS image for browser-local detection. |
| **Galaxy/Star Identifier** | In **SDSS Demo**, run a small neural network on 20 real teaching cutouts and compare its guesses with their reference labels. In **Your Upload**, inspect a detection from Sky Observation, switch preview bands, and see the upload model’s scores when available. |
| **Simulator** | Play or scrub a 105-minute simulated orbit with a moving spacecraft, Earth’s shadow, solar output, battery charge, and a mission log. In **Mission Control**, a solar fault at **T+12:00** pauses the replay for your choice. Two responses save the mission; three end in battery failure at different times. Replay a different choice without starting over. |

## Try it

### Simulator only, no install

Open [`orion-replay.html`](orion-replay.html) in a browser on your computer. If you’re viewing the file on GitHub, download it first. This standalone page works offline.

### Full dashboard

Use **Python 3.12+** and a modern browser. The initial build downloads pinned public data from SDSS and the teaching dataset; subsequent builds reuse local data. No API key, login, or server application is required.

```sh
git clone https://github.com/LoganRinberger/ORION.git
cd ORION
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r telescope/observation/requirements.txt -r telescope/classifier/requirements.txt
python dashboard/build_full.py
python -m http.server 8000 --bind 127.0.0.1 --directory dashboard/dist
```

Open **http://127.0.0.1:8000/**. On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell. Use the local server rather than opening the full dashboard from disk; the tabs communicate across same-origin frames.

### Inspect your own FITS file

1. In **Sky Observation**, go to **Analyze a new FITS image**. Choose a file or try the included SDSS sample.
2. Select a detected source on the image or in the list. Choose **Inspect in Identifier** to open the same source in **Your Upload**.
3. Switch available preview bands or export the detection CSV. Changing the preview does not change the model score.

An ordinary 2-D FITS image gets candidate outlines and measurements, **not** star/galaxy labels. Classification requires an aligned five-band SDSS cube in nanomaggies, with bands marked **u, g, r, i, z**. The viewer shows **Not scored** when format or crop quality prevents classification. The uncompressed limit is 64 MiB; spectral tables and tile-compressed images are not supported. Your selected file stays in memory in your browser. Refreshing clears it unless you save the CSV yourself.

## What the results mean

- An outline means ORION detected a patch of light, not that it verified an object. The built-in field had **251 candidates**, **212 unique catalog matches**, and **50 matches with a usable star/galaxy spectrum**. Missing or ambiguous references are kept separate from confirmed matches.
- **SDSS Demo** and **Your Upload** use different experimental models. The demo network matched **18/20** labels in a small teaching set, not a representative sky survey. The upload model matched **27/33** scored examples on a separate SDSS field, including only **4/10 galaxies**; SDSS’s own image labels matched all 33 on that subset. Unscored detections are not included in those 33. Model scores are **not calibrated probabilities**.
- The satellite telemetry is deterministic and simulated. The animation and orbit are schematic; the mission-abort freeze marks the last reported position, not a physical stop. ORION does not control a spacecraft or telescope, estimate object age or distance, or infer spectroscopic redshift from an image.

## Code and tests

- [Dashboard build](dashboard/README.md) · [Simulator](orion.py) · [Scenario definitions](build_replay.py)
- [Archived FITS detector](telescope/README.md) · [Full-field SDSS pilot](telescope/observation/README.md)
- [Teaching classifier](telescope/classifier/README.md) · [Upload model and benchmark](telescope/observation/upload/README.md) · [Upload inspector](telescope/observation/upload/bridge/README.md)

```sh
python -m unittest -v test_orion test_replay
(cd telescope/classifier && python -m unittest -v)
(cd telescope/observation && python -m unittest -v)
node --test telescope/observation/upload/test-upload.js telescope/observation/upload/bridge/test_bridge.js
```

The Node tests require Node.js 20+. To exercise the real sample in the upload tests, run them from the upload directory with `upload-example.fits` present, as described in the [upload README](telescope/observation/upload/README.md).

## Data credits

The observation and upload example use public [SDSS DR17 imaging](https://www.sdss4.org/dr17/imaging/imaging_access/) and [spectroscopic data](https://www.sdss4.org/dr17/spectro/). See [SDSS acknowledgments and citation guidance](https://www.sdss4.org/collaboration/citing-sdss/). The classifier demo uses [Kim & Brunner’s dl4astro teaching cutouts](https://github.com/edwardjkim/dl4astro). Archive inputs are fetched separately; they are not bundled as raw FITS files in this repository.
