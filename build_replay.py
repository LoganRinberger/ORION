"""Generate visual mission replay data from the existing telemetry simulator."""
import json
from dataclasses import asdict
from pathlib import Path
from orion import simulate

ROOT = Path(__file__).resolve().parent

def scenarios():
    orbit = list(simulate(6300))
    frames = sorted(set(range(0, 6301, 300)) | {3705, 5700})
    return {
        "eclipse": {"samples": [asdict(orbit[t]) for t in frames], "nominal": None},
        "fault": {"samples": [asdict(r) for r in simulate(15, 7)],
                  "nominal": [asdict(r) for r in simulate(15)]},
    }

def main():
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    html = (ROOT / "replay.template.html").read_text()
    js = (out / "replay.js").read_text()
    page = html.replace("__SIMULATION__", json.dumps(scenarios(), separators=(",", ":")))
    (out / "index.html").write_text(page)
    (ROOT / "orion-replay.html").write_text(page.replace('<script src="replay.js"></script>', '<script>'+js+'</script>'))

if __name__ == "__main__":
    main()
