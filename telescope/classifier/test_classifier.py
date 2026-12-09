import tempfile
import unittest
from pathlib import Path

import numpy as np

from classifier import CNN, evaluate, prepare, probs, restore, save


class TestClassifier(unittest.TestCase):
    def test_shape_checks(self):
        self.assertEqual(prepare(np.zeros((2,5,48,48))).shape,(2,5,32,32))
        with self.assertRaises(ValueError):
            prepare(np.zeros((2,1,48,48)))

    def test_conv_gradient(self):
        x=np.random.default_rng(44).normal(size=(2,5,32,32)).astype("f4")
        y=np.array([0,1])
        model=CNN()
        loss, grads=model.loss_gradients(x,y)
        ix=tuple(np.unravel_index(np.argmax(np.abs(grads[0])),grads[0].shape))
        init=model.params[0][ix]
        vals=[]
        for diff in [.0005,-.0005]:
            model.params[0][ix]=init+diff
            vals.append(model.loss_gradients(x,y)[0])
        self.assertTrue(np.isfinite(loss))
        self.assertAlmostEqual(float(grads[0][ix]),(vals[0]-vals[1])/.001,delta=.003)

    def test_saved_model_and_unsure(self):
        x=np.random.default_rng(9).normal(size=(2,5,32,32)).astype("f4")
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"model.npz"
            model=CNN()
            save(model,path)
            np.testing.assert_array_equal(probs(model,x),probs(restore(path),x))
        pr=np.array([[.61,.39],[.04,.96]])
        self.assertEqual(evaluate(np.array([0,1]),pr)["accepted"],1)


if __name__=="__main__":
    unittest.main()
