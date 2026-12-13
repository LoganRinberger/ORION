"""Fit a regularized five-band image-only pilot; score it once on another field."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

def features(directory):
    with (directory/'catalog.csv').open(newline='') as f:
        rows=[dict(id=r['id'],objid=r['catalog_id'],ra=float(r['ra']),dec=float(r['dec']),
                   x=float(r['x']),y=float(r['y']),label=r['catalog_spectrum'],
                   sdss=r['catalog_photo_type'])
              for r in csv.DictReader(f) if r['match']=='Matched' and r['catalog_spectrum'] in ('Galaxy','Star')]
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'labels.json'
        p.write_text(json.dumps(rows))
        return json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('features-node.js')),
                              str(directory/'aligned-ugriz.fits'),str(p)],text=True))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('train',type=Path);ap.add_argument('test',type=Path)
    ap.add_argument('--out',type=Path,default=Path('.'))
    args=ap.parse_args()
    a,b=features(args.train),features(args.test)
    train,test=[r for r in a['rows'] if r['features']],[r for r in b['rows'] if r['features']]
    assert not {r['objid'] for r in a['rows']} & {r['objid'] for r in b['rows']}
    # Bounding intervals are adequate for these specific far-separated fields (no RA wrap).
    assert min(r['ra'] for r in b['rows'])-max(r['ra'] for r in a['rows'])>1
    X=np.array([r['features'] for r in train]); y=[r['label']=='Galaxy' for r in train]
    scaling=StandardScaler().fit(X)
    model=LogisticRegression(C=.5,class_weight='balanced',max_iter=500).fit(scaling.transform(X),y)
    probs=model.predict_proba(scaling.transform([r['features'] for r in test]))[:,1]
    cutoff=.70
    for r,p in zip(test,probs):
        g='Galaxy' if p>=.5 else 'Star'
        r.update(top=g,score=float(max(p,1-p)),prediction=g if max(p,1-p)>=cutoff else 'Unsure')
    artifact=dict(mean=scaling.mean_.tolist(),scale=scaling.scale_.tolist(),
                  weight=model.coef_[0].tolist(),bias=float(model.intercept_[0]),cutoff=cutoff)
    summary=dict(train=len(train),test=len(test),spectra_train=len(a['rows']),spectra_test=len(b['rows']),
                 train_coverage=dict(Counter(r['status'] for r in a['rows'])),test_coverage=dict(Counter(r['status'] for r in b['rows'])),
                 top_correct=sum(r['top']==r['label'] for r in test),sdss_correct=sum(r['sdss']==r['label'] for r in test),
                 unsure=sum(r['prediction']=='Unsure' for r in test),
                 accepted_correct=sum(r['prediction']==r['label'] for r in test),
                 by_class={label:dict(total=sum(r['label']==label for r in test), top_correct=sum(r['top']==label and r['label']==label for r in test)) for label in ('Star','Galaxy')})
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'upload-model.js').write_text('globalThis.ORION_UPLOAD_MODEL='+json.dumps(artifact,allow_nan=False)+';\n')
    (args.out/'evaluation.json').write_text(json.dumps(dict(summary=summary,test=b['rows']),indent=2)+'\n')
    print(json.dumps(summary))
if __name__=='__main__':
    main()
