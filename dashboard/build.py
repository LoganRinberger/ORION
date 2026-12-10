"""Build a static distribution of both ORION dashboards from their own sources."""
from pathlib import Path
from shutil import copyfile
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CLASSIFIER = ROOT / "telescope" / "classifier"

def main():
    subprocess.run([sys.executable, str(ROOT / "build_replay.py")], check=True)
    subprocess.run(
        [sys.executable, str(CLASSIFIER / "viewer" / "build.py"), str(CLASSIFIER)],
        check=True,
    )
    output = HERE / "dist"
    for name, source, assets in (
        ("telemetry", ROOT / "dist", ("index.html", "replay.js")),
        ("classifier", CLASSIFIER / "viewer" / "dist",
         ("index.html", "app.js", "infer.js", "payload.js", "predictions.csv")),
    ):
        target = output / name
        target.mkdir(parents=True, exist_ok=True)
        for asset in assets:
            copyfile(source / asset, target / asset)
    copyfile(HERE / "index.html", output / "index.html")
    print(f"Built {output / 'index.html'}")

if __name__ == "__main__":
    main()
