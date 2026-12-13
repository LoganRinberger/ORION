"""Generate visual mission replay data from the existing telemetry simulator."""
import json
from dataclasses import asdict
from pathlib import Path
from orion import simulate

ROOT = Path(__file__).resolve().parent

def scenarios():
    duration = 6300
    fault_at = 7
    normal = list(simulate(duration))
    fault = list(simulate(duration, fault_at))
    depleted = next((r.time_s for r in fault if r.battery_pct == 0), None)
    times = set(range(0, duration + 1, 300)) | {5, fault_at, fault_at + 1, 15, 3705, 5700}
    if depleted is not None:
        times.add(depleted)
    frames = sorted(times)
    healthy = [asdict(normal[t]) for t in frames]
    return {
        "eclipse": {"samples": healthy, "nominal": None},
        "fault": {"samples": [asdict(fault[t]) for t in frames], "nominal": healthy, "abortAt": depleted},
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
