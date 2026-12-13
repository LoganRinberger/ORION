"""Build all three ORION tabs from pinned public inputs and checked-in models."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
import hashlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "telescope" / "observation"
UPLOAD = OBS / "upload"
DIST = ROOT / "dashboard" / "dist"
SCOUT = OBS / "inputs" / "scout-2662"
SCOUT_DIRS = (
    "https://data.sdss.org/sas/dr17/eboss/photoObj/frames/301/2662/1",
    "https://dr20.sdss.org/sas/dr20/prior-surveys/sdss4-dr17-eboss/photoObj/frames/301/2662/1",
)
HASHES = {
    "u": "3136e0900431f84ef0eda5a14db5f67231aeb3e58bea8a9d17d1bd24ee227e02",
    "g": "564959f7aad2cba8b0c9e3b954d5abb7cdb0d3612a2a674b9ccd9ce7b9436fc2",
    "r": "827dab3b1acaddd01c1263fe25448ddc60ad336b4fbb671c024005cb64a3b3a3",
    "i": "94fa68fd371633adb0ceb3f3f6deeb01ec25f7650fcc484b74c0ab5596e83d4b",
    "z": "d7908b586ab9b5bbba725809f6ebaf0b3a8503d207390bfe72efe2685a6338f9",
}

def run(*args, cwd=ROOT):
    subprocess.run([sys.executable, *map(str, args)], cwd=cwd, check=True)

def frame(band):
    filename = SCOUT / f"{band}.fits.bz2"
    expected = HASHES[band]
    if filename.exists() and hashlib.sha256(filename.read_bytes()).hexdigest() == expected:
        return filename
    errors = []
    for base in SCOUT_DIRS:
        url = f"{base}/frame-{band}-002662-1-0114.fits.bz2"
        try:
            with urlopen(url, timeout=100) as response:
                raw = response.read(8_000_001)
            if len(raw) > 8_000_000 or hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("Unexpected size or SHA-256")
            with NamedTemporaryFile(dir=SCOUT, delete=False) as out:
                out.write(raw)
            Path(out.name).replace(filename)
            return filename
        except (OSError, ValueError) as error:
            errors.append(str(error))
    raise RuntimeError(f"Could not fetch verified scout band {band}: {'; '.join(errors)}")

def make_example(output):
    # Reproduce the published 520×380 scout inset without staging a full aligned cube.
    import numpy as np
    from astropy.io import fits
    sys.path.insert(0, str(OBS))
    from observe_field import align, read_frame

    SCOUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        frames = dict(zip("ugriz", pool.map(frame, "ugriz")))
    image, wcs, _ = read_frame(frames["r"])
    y0, y1, x0, x1 = 370, 750, 500, 1020
    y, x = np.indices((y1-y0, x1-x0), dtype=float)
    sky = wcs.pixel_to_world(x+x0, y+y0)
    bands = []
    for band, path in frames.items():
        if band == "r":
            bands.append(image[y0:y1, x0:x1])
        else:
            data, source_wcs, _ = read_frame(path)
            bands.append(align(data, source_wcs, sky))
    h = wcs.slice((slice(y0,y1), slice(x0,x1))).to_header()
    h["BUNIT"] = "nanomaggy"
    h["ORNSRC"] = "SDSS DR17 2662/301/1/114"
    for i, band in enumerate(frames, 1):
        h[f"BAND{i}"] = band
    fits.writeto(output, np.stack(bands), h, overwrite=True, checksum=True)

def main():
    classifier = ROOT / "telescope" / "classifier"
    run("fetch_demo.py", cwd=classifier)
    run(ROOT / "dashboard" / "build.py")
    run("fetch.py", cwd=OBS)
    run("observe_field.py", "--data", "inputs", "--catalog", "inputs/reference.csv",
        "--out", "output", "--run", 752, "--rerun", 301, "--camcol", 5, "--field", 482,
        "--seeing", 1.960619, cwd=OBS)
    run("assemble.py", "output", DIST, cwd=OBS)
    sample = OBS / "inputs" / "upload-example.fits"
    make_example(sample)
    run(UPLOAD / "install_upload.py", DIST, sample)
    run(UPLOAD / "bridge" / "install_bridge.py", DIST)
    print(f"Built all three ORION tabs at {DIST / 'index.html'}")

if __name__ == "__main__":
    main()
