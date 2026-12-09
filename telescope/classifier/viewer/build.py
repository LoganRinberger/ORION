"""Rebuild the private-ready static viewer from the pinned numpy data and trained weights."""
import base64
import json
from pathlib import Path
import shutil
import sys
import numpy as np

here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here
sys.path.insert(0,str(src))
from classifier import prepare, data, restore, probs

raw,y=data(src/"data","test")
x=prepare(raw)
model=restore(src/"results/weights.npz")
p=probs(model,x)
def enc(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode("ascii")

samples=[]
for cut, inp, ref in zip(raw,x,y):
    frames=[]
    for band in -cut:
        lo,hi=np.percentile(band,[25,99.7])
        frame=np.clip((band-lo)/max(hi-lo,1e-8),0,1)
        frame=np.rint(255*np.sqrt(frame)).astype("uint8")
        frames.append(enc(frame))
    samples.append(dict(input=enc(inp.astype("<f4")),display=frames,reference=int(ref)))
obj=dict(classes=["Galaxy","Star"],weights=[w.ravel().tolist() for w in model.params],samples=samples,threshold=.8)
dist=here/"dist"
(dist/"payload.js").write_text("globalThis.ORION_DEMO="+json.dumps(obj,separators=(",",":"))+";\n")
(here/"parity.json").write_text(json.dumps(p.tolist()))
shutil.copyfile(src/"results/predictions.csv",dist/"predictions.csv")
