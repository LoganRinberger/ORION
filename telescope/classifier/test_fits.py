import tempfile
import unittest
from pathlib import Path
import numpy as np
from astropy.io import fits

from fits_inference import capture, classify, read_compatible
from classifier import data, prepare, probs, restore


class FitsContract(unittest.TestCase):
    def test_rejects_generic_fits(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"generic.fits"
            fits.PrimaryHDU(np.ones((5,48,48))).writeto(p)
            with self.assertRaisesRegex(ValueError,"Unsupported model input"):
                read_compatible(p)

    def test_roundtrip_scores(self):
        root=Path(__file__).resolve().parent
        archive=root/"data"
        weights=root/"results/weights.npz"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"capture.fits"
            capture(archive,3,p)
            raw,_=data(archive,"test")
            expected=probs(restore(weights),prepare(raw[3:4]))[0]
            actual=classify(p,weights)
            np.testing.assert_allclose(list(actual["scores"].values()),expected,atol=1e-7)
            self.assertEqual(actual["class"],"galaxy")


if __name__=="__main__":
    unittest.main()
