"""Simulate an SDSS cutout capture as FITS, then classify within the model's domain."""
import argparse
import json
from pathlib import Path

from astropy.io import fits
import numpy as np

from classifier import CLASSES, THRESHOLD, data, prepare, probs, restore

BANDS="ugriz"
FORMAT="SDSS5V1"


def capture(archive, index, output):
    frames, _=data(archive,"test")
    if not 0<=index<len(frames):
        raise ValueError(f"Sample must be between 0 and {len(frames)-1}")
    prepare(frames[index:index+1])
    h=fits.Header({"ORNFMT":FORMAT,"TELESCOP":"SDSS","BANDS":BANDS,"BUNIT":"LUPTITUDE",
                   "ORIGIN":"Kim & Brunner dl4astro demo","SAMPLE":index})
    fits.PrimaryHDU(np.ascontiguousarray(frames[index],dtype="f4"),header=h).writeto(output,checksum=True)


def read_compatible(path):
    with fits.open(path,memmap=False) as hdus:
        hdu=hdus[0]
        h=hdu.header
        requirements={"ORNFMT":FORMAT,"TELESCOP":"SDSS","BANDS":BANDS,"BUNIT":"LUPTITUDE"}
        if any(h.get(k)!=v for k,v in requirements.items()) or hdu.data is None or hdu.data.shape!=(5,48,48):
            raise ValueError("Unsupported model input. Expected a validated ORION SDSS5V1 cutout; do not relabel a 2-D exposure.")
        return prepare(hdu.data[None,...])


def classify(path, weights):
    p=probs(restore(weights),read_compatible(path))[0]
    i=int(p.argmax())
    return {"input":path.name,"class":CLASSES[i] if p[i]>=THRESHOLD else "unsure",
            "top_score":float(p[i]),"scores":dict(zip(CLASSES,map(float,p))),
            "threshold":THRESHOLD,"note":"Experimental scores, not calibrated probabilities."}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="command",required=True)
    cap=subs.add_parser("capture")
    cap.add_argument("--archive",type=Path,default=Path("data"))
    cap.add_argument("--sample",type=int,required=True,help="Zero-based held-out sample")
    cap.add_argument("--out",type=Path,required=True)
    pred=subs.add_parser("classify")
    pred.add_argument("image",type=Path)
    pred.add_argument("--weights",type=Path,default=Path("results/weights.npz"))
    args=parser.parse_args()
    try:
        if args.command=="capture":
            capture(args.archive,args.sample,args.out)
            print(args.out)
        else:
            print(json.dumps(classify(args.image,args.weights),indent=2))
    except (OSError,ValueError) as ex:
        parser.error(str(ex))


if __name__=="__main__":
    main()
