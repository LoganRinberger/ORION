"""Add a prepared sky observation and make it ORION's landing view."""
import argparse
from pathlib import Path
from shutil import copyfile

HERE = Path(__file__).resolve().parent
TAB = '<button type="button" id="tab-observation" role="tab" aria-selected="true" aria-controls="observation">Sky Observation</button>'
CLASSIFIER = '<button type="button" id="tab-classifier" role="tab" aria-selected="false" aria-controls="classifier" tabindex="-1">Galaxy/Star Identifier</button>'
SIMULATOR = '<button type="button" id="tab-telemetry" role="tab" aria-selected="false" aria-controls="telemetry" tabindex="-1">Simulator</button>'
PANEL = '<section id="observation" role="tabpanel" aria-labelledby="tab-observation"><iframe title="Full-field SDSS observation" src="observation/index.html"></iframe></section>'
BASE_TELEMETRY = '<button type="button" id="tab-telemetry" role="tab" aria-selected="true" aria-controls="telemetry">Satellite Telemetry</button>'
BASE_PANEL = 'id="telemetry" role="tabpanel" aria-labelledby="tab-telemetry">'
FALLBACK = 'Open <a href="telemetry/index.html">Satellite Telemetry</a> or <a href="classifier/index.html">Galaxy/Star Identifier</a>. Both dashboards require JavaScript.'
ALL_FALLBACK = 'Open <a href="observation/index.html">Sky Observation</a>, <a href="classifier/index.html">Galaxy/Star Identifier</a>, or <a href="telemetry/index.html">Simulator</a>. The interactive controls require JavaScript.'

def assemble(build, dashboard):
    index = dashboard / 'index.html'
    shell = index.read_text()
    if 'id="tab-observation"' not in shell:
        original_tabs = BASE_TELEMETRY + '\n' + CLASSIFIER
        if original_tabs not in shell or BASE_PANEL not in shell or '<noscript>' not in shell:
            raise ValueError('Unrecognized dashboard shell; rebuild the base dashboard first')
        shell = (shell.replace(original_tabs, '\n'.join((TAB, CLASSIFIER, SIMULATOR)), 1)
                 .replace(BASE_PANEL, BASE_PANEL[:-1]+' hidden>', 1)
                 .replace('title="Satellite telemetry replay" src="telemetry/index.html"',
                          'title="Satellite telemetry replay" src="telemetry/index.html" loading="lazy"', 1)
                 .replace('repeat(2,minmax(0,1fr))', 'repeat(3,minmax(0,1fr))', 1)
                 .replace('max-width:540px','max-width:720px', 1)
                 .replace('<noscript>', PANEL + '\n<noscript>', 1)
                 .replace(FALLBACK, ALL_FALLBACK, 1))
    target = dashboard / 'observation'
    target.mkdir(parents=True, exist_ok=True)
    for asset in ('field.webp', 'field.js', 'catalog.csv'):
        copyfile(build / asset, target / asset)
    copyfile(HERE / 'index.html', target / 'index.html')
    index.write_text(shell)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('build', type=Path)
    p.add_argument('dashboard', type=Path)
    a = p.parse_args()
    assemble(a.build, a.dashboard)
