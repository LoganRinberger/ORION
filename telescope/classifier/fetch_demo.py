"""Fetch and verify the four small, pinned SDSS demo arrays."""
import hashlib
from pathlib import Path
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/edwardjkim/dl4astro/93a89424d0c1139926157c5270a915160a3807cb/data/"
FILES = {
    "sdss_test_images.npy":"8bf3c5beeeab6f1bc3031bc085c877f58c26ba2719be67774a3c626ff6e152e3",
    "sdss_test_labels.npy":"7d8bb2ed9cb280a2e9d691cf3d9fb6344dc1f9719d7703bf3a76bc6711d8b245",
    "sdss_training_images.npy":"81999f42dd796c7958edef08b8ad612b86a48c1ecee921311e1d907af976c4eb",
    "sdss_training_labels.npy":"1b9bb810d8b1af5f212f36c2bf588137d26ddfbc5bb19df7c4381d846d74f133",
}


def main():
    out = Path("data")
    out.mkdir(exist_ok=True)
    for name, sha in FILES.items():
        path = out / name
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha:
            continue
        with urlopen(BASE + name, timeout=45) as r:
            b = r.read(6_000_001)
        if len(b) > 6_000_000 or hashlib.sha256(b).hexdigest() != sha:
            raise ValueError(f"Checksum mismatch for {name}")
        path.write_bytes(b)
        print(path)


if __name__ == "__main__":
    main()
