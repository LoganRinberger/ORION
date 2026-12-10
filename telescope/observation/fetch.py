"""Retrieve the public SDSS pilot inputs and check their SHA-256 digests."""
import hashlib
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

BASE='https://data.sdss.org/sas/dr17/eboss/photoObj/frames/301/752/5'
MIRROR='https://dr20.sdss.org/sas/dr20/prior-surveys/sdss4-dr17-eboss/photoObj/frames/301/752/5'
CAS='https://skyserver.sdss.org/dr17/SkyServerWS/SearchTools/SqlSearch'
HASHES=dict(u='af501653e6fefb1afe9c8136a588cf5ba21f3b8f7276a462ebd044cebeb94d7c',
g='4e7913a0cc60d37c761e3b50302d0335bd03f5686155e32a26851697bed76b26',
r='c151c35fdab899e1831164c0726d82629785968fc40967258a2e31466871e7ea',
i='c5b2a33f68f245cd80630351fef920eb4fe968178607003da83b8d7debba68cc',
z='1e7086bb626da1df08823db93f37c0fcc9a00e88966602eed79af2737d508cfe')
REF='c856c6ce8539dce4389881854dd3c41e236878ebd097831be136b17e090e5772'

def get(path,urls,expected):
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==expected:
        return
    errors=[]
    for url in urls:
        try:
            with urlopen(url,timeout=120) as response:
                data=response.read(8_000_001)
            if len(data)>8_000_000 or hashlib.sha256(data).hexdigest()!=expected:
                raise ValueError('Size or SHA-256 mismatch')
            path.write_bytes(data)
            return
        except (OSError,ValueError) as error:
            errors.append(str(error))
    raise RuntimeError(f'{path.name}: '+ '; '.join(errors))

def main():
    directory=Path('inputs')
    directory.mkdir(exist_ok=True)
    for band,expected in HASHES.items():
        name=f'frame-{band}-000752-5-0482.fits.bz2'
        get(directory/f'{band}.fits.bz2',[f'{root}/{name}' for root in (BASE,MIRROR)],expected)
    snapshot=Path(__file__).with_name('reference.csv')
    if snapshot.exists() and hashlib.sha256(snapshot.read_bytes()).hexdigest()==REF:
        (directory/'reference.csv').write_bytes(snapshot.read_bytes())
        return
    query=Path(__file__).with_name('query.sql').read_text()
    get(directory/'reference.csv',[CAS+'?'+urlencode(dict(cmd=query,format='csv'))],REF)

if __name__=='__main__':
    main()
