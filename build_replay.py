"""Generate visual mission replay data from the existing telemetry simulator."""
import json
from dataclasses import asdict
from pathlib import Path
from orion import simulate

ROOT = Path(__file__).resolve().parent

DURATION = 6300
FAULT_AT = 720
OPTIONS = {
    "monitor": {
        "label": "Monitor without intervening",
        "hint": "Keep the current settings and watch the battery.",
        "event": "No corrective command sent.",
        "result": "The degraded array never met the spacecraft’s power demand.",
    },
    "reset": {
        "label": "Restart the solar controller",
        "hint": "Reboot the solar power electronics and wait for them to come back.",
        "event": "Solar controller restart commanded.",
        "effectAt": FAULT_AT + 120,
        "effect": "Controller restarted. Full 120 W output restored in sunlight.",
        "result": "The controller restart restored full solar power. The spacecraft made it through eclipse and is charging again.",
    },
    "reserve": {
        "label": "Enable temporary power saving",
        "hint": "Reduce the onboard load for 15 simulated minutes.",
        "event": "Power saving enabled. Demand dropped from 70 W to 65 W.",
        "effectAt": FAULT_AT + 900,
        "effect": "The power-saving window expired. Normal 70 W demand resumed.",
        "result": "Power saving delayed battery depletion, but it did not restore the solar array.",
    },
    "payload": {
        "label": "Run a high-power payload diagnostic",
        "hint": "Collect more diagnostic data while leaving the array settings alone.",
        "event": "Payload diagnostic started. Onboard demand increased to 95 W.",
        "result": "The diagnostic drew extra power without restoring the array, so the battery ran out sooner.",
    },
    "backup": {
        "label": "Switch to the backup power feed",
        "hint": "Route the solar array through the redundant electronics.",
        "event": "Backup power feed switch commanded.",
        "effectAt": FAULT_AT + 30,
        "effect": "Backup feed online. 100 W available in sunlight.",
        "result": "The backup feed restored enough solar power to run the spacecraft and recharge, though output remained below normal.",
    },
}

def profile(option):
    def apply(t, in_eclipse, solar, load):
        if t < FAULT_AT:
            return solar, load
        if option == 'reset' and t >= OPTIONS[option]['effectAt'] and not in_eclipse:
            solar = 120.0
        if option == 'backup' and t >= OPTIONS[option]['effectAt'] and not in_eclipse:
            solar = 100.0
        if option == 'reserve' and t < OPTIONS[option]['effectAt']:
            load = 65.0
        if option == 'payload':
            load = 95.0
        return solar, load
    return apply

def scenarios():
    normal = list(simulate(DURATION))
    branches = {key: list(simulate(DURATION, FAULT_AT, power_profile=profile(key))) for key in OPTIONS}
    depleted = {key: next((r.time_s for r in rows if r.battery_pct == 0), None) for key, rows in branches.items()}
    times = set(range(0, DURATION + 1, 300)) | {FAULT_AT, FAULT_AT + 1, 3705, 5700}
    times |= {value for value in depleted.values() if value is not None}
    times |= {o['effectAt'] for o in OPTIONS.values() if 'effectAt' in o}
    frames = sorted(times)
    healthy = [asdict(normal[t]) for t in frames]
    return {
        "decisionAt": FAULT_AT,
        "eclipse": {"samples": healthy, "nominal": None},
        "fault": {"samples": [asdict(branches['monitor'][t]) for t in frames], "nominal": healthy},
        "responses": {key: dict(OPTIONS[key], samples=[asdict(rows[t]) for t in frames],
                               abortAt=depleted[key]) for key,rows in branches.items()},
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
