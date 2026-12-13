"""ORION: deterministic toy satellite telemetry, not a flight model."""
import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Telemetry:
    spacecraft_id: str
    time_s: int
    orbit_phase_pct: float
    altitude_km: float
    in_eclipse: bool
    solar_w: float
    load_w: float
    battery_pct: float


def simulate(seconds: int, fault_at: int | None = None, *, power_profile=None):
    """Yield one sample at t=0 and after each simulated second."""
    if seconds < 0 or (fault_at is not None and not 0 <= fault_at <= seconds):
        raise ValueError("duration must be nonnegative; fault time must be within it")
    battery_wh = 80.0
    for t in range(seconds + 1):
        phase = (t % 5700) / 5700
        in_eclipse = phase >= 0.65
        solar_w = 0.0 if in_eclipse else (
            15.0 if fault_at is not None and t >= fault_at else 120.0
        )
        load_w = 70.0
        if power_profile is not None:
            solar_w, load_w = power_profile(t, in_eclipse, solar_w, load_w)
        yield Telemetry(
            "ORION-001", t, round(100 * phase, 3), 550.0, in_eclipse,
            solar_w, load_w, round(battery_wh, 4)
        )
        # Integrate power over the following second. Capacity is 100 Wh.
        battery_wh = min(100.0, max(0.0, battery_wh + (solar_w - load_w) / 3600))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--fault-at", type=int, help="Second at which solar output drops")
    parser.add_argument("--output", type=Path, help="Write JSON Lines to this file")
    args = parser.parse_args()
    if args.seconds < 0 or (
        args.fault_at is not None and not 0 <= args.fault_at <= args.seconds
    ):
        parser.error("duration must be nonnegative; fault time must be within it")
    samples = simulate(args.seconds, args.fault_at)
    if args.output:
        with args.output.open("w", encoding="utf-8") as f:
            for row in samples:
                print(json.dumps(asdict(row)), file=f)
    else:
        for row in samples:
            print(json.dumps(asdict(row)))


if __name__ == "__main__":
    main()
