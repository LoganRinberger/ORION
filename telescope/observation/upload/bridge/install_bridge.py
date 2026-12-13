"""Wire the local upload inspector into a built ORION dashboard."""
from pathlib import Path
from shutil import copyfile
import argparse

def install(root):
    here=Path(__file__).resolve().parent
    root_html=root/'index.html'
    observation=root/'observation'
    classifier=root/'classifier'
    assert observation.is_dir() and classifier.is_dir()
    p=observation/'index.html'
    s=p.read_text()
    if 'id="upload-inspect"' not in s:
        old='<button id="upload-csv" type="button">'
        assert old in s
        p.write_text(s.replace(old,'<button id="upload-inspect" type="button" hidden>Inspect in Identifier</button>\n   '+old,1))
    copyfile(here.parent/'upload-lab.js',observation/'upload-lab.js')
    p=classifier/'index.html'
    s=p.read_text()
    if 'id="inspect-local"' not in s:
        assert '</header>' in s and '</main>' in s and '</head>' in s and '</body>' in s
        content=(here/'identifier-view.html').read_text()
        s=s.replace('</header>','</header>\n'+content+'<div id="inspect-demo-panel">',1)
        s=s.replace('</main>','</div></main>',1)
        s=s.replace('<p class="subtitle">','<p class="subtitle" id="identifier-intro">',1)
        s=s.replace('</head>','<link rel="stylesheet" href="identifier-view.css"></head>',1)
        s=s.replace('</body>','<script src="identifier-view.js"></script></body>',1)
        p.write_text(s)
    for asset in ('identifier-view.css','identifier-view.js'):
        copyfile(here/asset,classifier/asset)
    s=root_html.read_text()
    if '<script src="bridge-router.js">' not in s:
        assert '</body>' in s
        root_html.write_text(s.replace('</body>','<script src="bridge-router.js"></script></body>',1))
    copyfile(here/'bridge-router.js',root/'bridge-router.js')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    install(p.parse_args().root)
