"""Install the upload and wavelength calculators into the prepared dashboard."""
from pathlib import Path
from shutil import copyfile
import argparse

def install(root, sample_path):
    here=Path(__file__).resolve().parent
    observation=root/'observation'
    index=observation/'index.html'
    html=index.read_text()
    if 'id="upload-lab"' not in html:
        assert '</head>' in html and '<footer>' in html and '</body>' in html
        html=html.replace('</head>','<link rel="stylesheet" href="upload-lab.css"></head>',1)
        html=html.replace('<footer>',(here/'upload-lab.html').read_text()+'<footer>',1)
        html=html.replace('</body>','<script src="upload-core.js"></script><script src="upload-model.js"></script><script src="upload-lab.js"></script></body>',1)
        index.write_text(html)
    for name in ('upload-core.js','upload-lab.js','upload-model.js','upload-lab.css'):
        copyfile(here/name,observation/name)
    copyfile(sample_path,observation/'upload-example.fits')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('sample_path',type=Path)
    a=p.parse_args()
    install(a.root,a.sample_path)
