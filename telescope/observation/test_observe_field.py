import csv
import tempfile
import unittest
from pathlib import Path
import numpy as np
from astropy.wcs import WCS
from observe_field import align, match, read_catalog, shape_guess

def position(ra,dec=0):
    return dict(ra=ra,dec=dec)

class FieldTest(unittest.TestCase):
    def test_alignment_uses_wcs_not_pixel_index(self):
        def w(crpix):
            return WCS(dict(NAXIS=2,CTYPE1='RA---TAN',CTYPE2='DEC--TAN',CRPIX1=crpix,
                            CRPIX2=4,CRVAL1=215,CRVAL2=.5,CDELT1=-1/3600,CDELT2=1/3600))
        image=np.zeros((8,8),dtype=float);image[3,4]=1
        y,x=np.indices(image.shape)
        projected=align(image,w(5),w(4).pixel_to_world(x,y))
        self.assertAlmostEqual(projected[3,3],1,places=6)
        self.assertTrue(np.isnan(projected[3,7]))

    def test_crossmatch_keeps_unique_ambiguous_and_unmatched_separate(self):
        result=match([position(359.99999),position(1),position(1.0001),position(3)],
                     [position(0),position(1.00005)])
        self.assertEqual([r[0] for r in result],['Matched','Ambiguous','Ambiguous','No match'])
        self.assertAlmostEqual(result[0][2],.036,places=3)

    def test_duplicate_spectra_do_not_duplicate_imaging_source(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'ref.csv'
            p.write_text('#Table1\nobjID,ra,dec,photo_type,seeing,specObjID,spec_class,zWarning\n10,0,0,6,2,11,STAR,0\n10,0,0,6,2,12,GALAXY,4\n20,1,0,3,2,13,STAR,0\n20,1,0,3,2,14,GALAXY,0\n')
            ref=read_catalog(p)
            self.assertEqual(len(ref),2)
            self.assertEqual(ref[0]['spectrum'],'Star')
            self.assertEqual(ref[0]['spec_ids'],['11'])
            self.assertEqual(ref[1]['spectrum'],'Conflicting spectra')

    def test_shape_can_abstain(self):
        self.assertEqual([shape_guess(r,f) for r,f in [(1,0),(1.2,0),(1.6,0),(1.6,1)]],
                         ['Star-like','Unsure','Galaxy-like','Unsure'])

if __name__=='__main__':
    unittest.main()
