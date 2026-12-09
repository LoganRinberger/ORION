import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

from observe import locate, observe, read_frame


def scene():
    wcs = WCS(naxis=2)
    wcs.wcs.crpix = [33., 33.]
    wcs.wcs.cdelt = [-.001, .001]
    wcs.wcs.crval = [83., -3.]
    wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    y, x = np.mgrid[:64, :64]
    image = np.random.default_rng(42).normal(15, .8, (64, 64))
    image += 50 * np.exp(-((x - 32)**2 + (y - 32)**2) / 5.)
    image += 30 * np.exp(-((x - 15)**2 + (y - 46)**2) / 5.)
    image[:3, :] = np.nan
    return image.astype("f4"), wcs.to_header()


class TelescopeTests(unittest.TestCase):
    def test_coordinate_and_candidate_recovery(self):
        rows, _, _ = locate(*scene())
        self.assertEqual(len(rows), 2)
        self.assertEqual([r["id"] for r in rows], ["ORI-0001", "ORI-0002"])
        self.assertAlmostEqual(rows[0]["x_px"], 32, delta=.15)
        self.assertAlmostEqual(rows[0]["y_px"], 32, delta=.15)
        self.assertAlmostEqual(rows[0]["ra_icrs_deg"], 83, places=3)

    def test_blank_and_unusable_frames(self):
        self.assertEqual(locate(np.zeros((64, 64), dtype="f4"), fits.Header())[0], [])
        with self.assertRaises(ValueError):
            locate(np.full((64, 64), np.nan), fits.Header())

    def test_roundtrip_and_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            data, hdr = scene()
            fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(np.zeros_like(data), name="DQ"),
                          fits.ImageHDU(data, hdr, name="SCI")]).writeto(p / "test.fits")
            self.assertEqual(read_frame(p / "test.fits")[2], 2)
            out = p / "out"
            summary = observe(p / "test.fits", out, None, 5, 6, "Test", None, 2)
            self.assertEqual(summary["candidates"], 2)
            self.assertEqual(summary["sha256"], hashlib.sha256((p / "test.fits").read_bytes()).hexdigest())
            self.assertEqual((out / "capture.fits").read_bytes(), (p / "test.fits").read_bytes())
            with (out / "catalog.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 2)
            self.assertTrue((out / "annotated.png").stat().st_size > 1000)
            self.assertIn('id="ORI-0002"', (out / "viewer.html").read_text())


if __name__ == "__main__":
    unittest.main()
