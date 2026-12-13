# Your Upload browser bridge

Build both dashboards, assemble Sky Observation and install the FITS upload section first.
Then run `python bridge/install_bridge.py /path/to/dashboard/dist` from the upload folder.
Serve the dashboard over HTTP(S); direct file:// pages do not exchange data.

Sky Observation keeps the parsed image in its own page memory and sends only the
selected preview crops and detection/score metadata through the parent dashboard.
Messages are restricted to the expected same-origin iframe windows. No files,
thumbnail data or results are sent to a backend or written to browser storage.
Reloading the dashboard clears the session. The original SDSS Demo is unchanged.

The Identifier never runs the demo neural network on custom uploads. Its Your
Upload view displays the separate uploaded-image model's output as-is, or Not
scored for unsupported crops and single-band files. Band changes only affect the
preview. Picking a detection in either view updates the other.
