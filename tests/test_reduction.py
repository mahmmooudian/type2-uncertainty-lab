import itertools,unittest
import numpy as np
from fuzzy_lab.reduction import reduce_interval,reference
from fuzzy_lab.timeseries import batch_reduce

class ReducerTests(unittest.TestCase):
    def assert_match(self,y,l,u):
        exp=reference(y,l,u)
        for method in ("km","ekm"):
            got=reduce_interval(y,l,u,method)
            np.testing.assert_allclose([got.left,got.right],[exp.left,exp.right],atol=1e-10,rtol=1e-10)
            self.assertLessEqual(got.left,got.right)
    def test_slide_example(self):
        for method in ("km","ekm"):
            iv=reduce_interval([0,10],[.25,.5],[1,1],method)
            self.assertAlmostEqual(iv.left,10/3);self.assertAlmostEqual(iv.right,8)
    def test_random_oracle(self):
        rng=np.random.default_rng(42)
        for n in (1,2,3,7,16,81,243):
            for _ in range(50):
                y=rng.normal(size=n);l=rng.random(n)*.8;u=l+(1-l)*rng.random(n)
                self.assert_match(y,l,u)
    def test_vertex_oracle(self):
        rng=np.random.default_rng(4)
        for n in range(1,8):
            for _ in range(8):
                y=rng.normal(size=n);l=rng.random(n)*.8;u=l+(1-l)*rng.random(n)
                vertices=[np.where(mask,u,l) for mask in itertools.product([False,True],repeat=n)]
                values=[float(w@y/w.sum()) for w in vertices]
                iv=reduce_interval(y,l,u)
                np.testing.assert_allclose([iv.left,iv.right],[min(values),max(values)],atol=1e-12)
    def test_zero_and_ties(self):
        for case in [([1,2,3],[0,0,0],[0,1,1]),([2,2,2],[0,0,0],[1,1,1]),
                     ([1,2,3],[0,0,0],[1,0,0]),([0,1,1,2],[0,.1,.1,0],[1,.2,.3,1]),
                     ([1,2,3],[0,1e-250,0],[1e-200,1e-200,1e-200])]:
            self.assert_match(*case)
    def test_type1_collapse(self):
        iv=reduce_interval([3,5],[.2,.3],[.2,.3]);self.assertAlmostEqual(iv.left,4.2);self.assertEqual(iv.width,0)
    def test_invalid(self):
        for args in [([],[],[]),([1],[0],[0]),([1],[-1],[1]),([1],[.5],[.4]),([float('nan')],[.1],[.3]),([1],[0],[1.1])]:
            with self.assertRaises(ValueError):reduce_interval(*args)
    def test_batch_crosscheck(self):
        rng=np.random.default_rng(15)
        for n in (2,16,32):
            v=rng.normal(size=(100,n));l=rng.random((100,n))*.5;u=l+(1-l)*rng.random((100,n))
            a,b=batch_reduce(v,l,u)
            ref=[reduce_interval(y,x,w) for y,x,w in zip(v,l,u)]
            np.testing.assert_allclose(a,[r.left for r in ref],atol=1e-11)
            np.testing.assert_allclose(b,[r.right for r in ref],atol=1e-11)
