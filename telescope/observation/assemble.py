"""Add the prepared observation to the combined ORION dashboard output."""
from pathlib import Path
from shutil import copyfile
import argparse

HERE = Path(__file__).resolve().parent
TAB = '<button type="button" id="tab-observation" role="tab" aria-selected="false" aria-controls="observation" tabindex="-1">Sky Observation</button>'
PANEL = '<section id="observation" role="tabpanel" aria-labelledby="tab-observation" hidden><iframe title="Full-field SDSS observation" src="observation/index.html" loading="lazy"></iframe></section>'

def assemble(build, account_dir):
    target=account_dir/'observation'
    target.mkdir(parents=True,exist_ok=True)
    for asset in ('field.webp','field.js','catalog.csv'): copyfile(build/asset,target/asset)
    copyfile(HERE/'index.html',target/'index.html')
    index=account_dir/'index.html'
    old=index.read_text()
    if 'id="tab-observation"' not in old:
        if '</nav>' not in old or '<noscript>' not in old:
            raise ValueError('Unrecognized mission dashboard shell')
        text=old.replace('repeat(2,minmax(0,1fr))','repeat(3,minmax(0,1fr))').replace('max-width:540px','max-width:720px')
        text=text.replace('</nav>',TAB+'\n</nav>',1).replace('<noscript>',PANEL+'\n<noscript>',1)
        index.write_text(text)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build',type=Path)
    p.add_argument('dashboard',type=Path)
    args=p.parse_args()
    assemble(args.build,args.dashboard)
