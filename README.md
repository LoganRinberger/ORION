# ORION

A dependency-free Python satellite telemetry simulator and a browser dashboard with a spacecraft view, a compressed 105-minute replay for both a normal eclipse and a persistent solar fault. All telemetry is synthetic. ORION does not connect to real spacecraft or hardware.

## Open the combined dashboard

See [Mission Dashboard setup](dashboard/README.md) for the tabbed app: **Satellite Telemetry** and **Galaxy/Star Identifier**. The standalone telemetry replay still runs without installing the classifier dependencies.

## See the replay

Open `orion-replay.html` in a browser. Choose **Normal orbit / eclipse** or **Solar array fault**, then play, pause, step through frames or scrub the timeline. The spacecraft view shows the same data as the charts. In the normal replay the panels go dark in Earth's shadow and recover without a fault alert; fault mode retains the healthy baseline beside the fault run. Both use the same timestamps and chart scales. Switching modes pauses the replay at the same time for comparison. The original fault still starts at T+7 s. In the fault run the battery reaches zero at T+81:59; playback freezes there and reports “Battery Failure. Mission Aborted.” The shared chart scale and healthy run still extend to T+105:00. The frozen position is the last reported point, not a physical change to the orbit.

- **T+7 s:** The injected solar fault drops output from 120 W to 15 W. The event log flags low solar output while the satellite is sunlit.
- **T+8 s:** Battery charge starts to diverge. The simulator applies each power reading over the following second, so the effect first appears in the next sample.
- A normal eclipse can also reduce solar output to zero. The detection rule excludes eclipse rather than treating every power drop as a fault.

## Run locally

Requires Python 3.10+ for the simulator and build; the replay HTML needs only a browser.

```sh
python3 orion.py --seconds 15 --output nominal.jsonl
python3 orion.py --seconds 15 --fault-at 7 --output fault.jsonl
python3 -m unittest -v
python3 build_replay.py
```

On Windows, use `py` instead of `python3`. Open `dist/index.html` to view the regenerated dashboard. The build embeds the two runs into the HTML template; `dist/replay.js` draws the plots and handles playback. The offline single-file copy, `orion-replay.html`, is a snapshot of this version.

The telemetry tests check one sample per second and repeatability, the solar fault and battery response, eclipse and orbit wrap, and battery bounds plus invalid input handling.
