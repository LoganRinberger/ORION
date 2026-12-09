"""Fetch a small fixed set of public FITS examples, then run ORION."""
import argparse
from pathlib import Path
from urllib.request import Request, urlopen

from observe import observe

ROOT = "https://raw.githubusercontent.com/astropy/photutils-datasets/"
EXAMPLES = {
    "m67": ("M67 star field", ROOT + "8c97b4fa3a6c9e6ea072faeed2d49a20585658ba/data/M6707HH.fits"),
    "horsehead": ("Horsehead Nebula / DSS2 Red", "https://archive.stsci.edu/cgi-bin/dss_search?v=poss2ukstu_red&r=05%2041%2000&d=-02%2027%2045&e=J2000&h=12&w=12&f=fits&c=none"),
    "spitzer": ("Spitzer / 4.5 micron", ROOT + "main/data/spitzer_example_image.fits"),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", nargs="+", choices=EXAMPLES)
    p.add_argument("--out", type=Path, default=Path("output"))
    p.add_argument("--sigma", type=float, default=5.)
    p.add_argument("--minarea", type=int, default=6)
    a = p.parse_args()
    if not 0 < a.sigma < float("inf") or a.minarea < 1:
        p.error("sigma and minarea must be positive")
    inputs = a.out / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    for key in dict.fromkeys(a.target):
        title, url = EXAMPLES[key]
        frame = inputs / (key + ".fits")
        if not frame.exists():
            with urlopen(Request(url, headers={"User-Agent": "ORION-FITS-demo/1.0"}), timeout=45) as res:
                data = res.read(24 * 1024 * 1024 + 1)
            if len(data) > 24 * 1024 * 1024 or not data.startswith(b"SIMPLE  ="):
                raise ValueError(f"{key}: response was not a supported small FITS file")
            frame.write_bytes(data)
        result = observe(frame, a.out / key, None, a.sigma, a.minarea, title, url, 18)
        print(f"{key}: {result['candidates']} candidates → {a.out / key}")


if __name__ == "__main__":
    main()
