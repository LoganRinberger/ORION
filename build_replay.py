"""Generate the static dashboard using the existing ORION simulator."""
import json
from dataclasses import asdict
from pathlib import Path

root = Path(__file__).resolve().parent
from orion import simulate

fault_at = 7
data = {
    "nominal": [asdict(row) for row in simulate(15)],
    "scenario": [asdict(row) for row in simulate(15, fault_at)],
    "faultAt": fault_at,
}
(root / "dist").mkdir(exist_ok=True)
html = (root / "replay.template.html").read_text(encoding="utf-8")
(root / "dist" / "index.html").write_text(html.replace("__SIMULATION__", json.dumps(data)), encoding="utf-8")
