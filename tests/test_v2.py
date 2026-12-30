import unittest,json,hashlib
from pathlib import Path
import numpy as np
from fuzzy_lab.gt2 import alpha_centroid,discrete_oracle,tsk_alpha_predict
from fuzzy_lab.certified_control import contraction_certificate,bounded_tracking
from fuzzy_lab.field_study import windowed,fold_slices,Gate,finite_quantile,run_fold,GRID,paired_summary
from fuzzy_lab.timeseries import LinearTSK
from fastapi.testclient import TestClient
from fuzzy_lab.api import app

class AlphaTests(unittest.TestCase):
    def test_exact_plane_endpoints(self):
        rng=np.random.default_rng(42)
        for _ in range(20):
            v=rng.normal(size=3);l=rng.uniform(0,.3,3);u=l+rng.uniform(.1,.6,3);m=(l+u)/2
            r=alpha_centroid(v,l,m,u,9)
            for i,a in enumerate(r.alpha):
                a0,b0=discrete_oracle(v,l,m,u,a,grid=5)
                np.testing.assert_allclose([r.left[0,i],r.right[0,i]],[a0,b0],atol=1e-12)
            self.assertTrue(np.all(np.diff(r.left[0])>=-1e-12))
            self.assertTrue(np.all(np.diff(r.right[0])<=1e-12))
            self.assertLessEqual(r.left[0,0],r.crisp[0])
            self.assertGreaterEqual(r.right[0,0],r.crisp[0])
    def test_singleton_and_symmetry(self):
        a=alpha_centroid([1,3],[.4,.4],[.4,.4],[.4,.4],3)
        self.assertAlmostEqual(a.crisp[0],2);self.assertAlmostEqual(a.area[0],0)
        b=alpha_centroid([-1,1],[.1,.1],[.4,.4],[.8,.8],65)
        self.assertAlmostEqual(b.crisp[0],0)
    def test_convergence_and_invalid(self):
        x=[0,1,7];l=[.02,.1,.4];m=[.2,.3,.5];u=[.9,.8,.7]
        vals=[alpha_centroid(x,l,m,u,n).crisp[0] for n in (9,33,129,257)]
        self.assertLess(abs(vals[2]-vals[3]),abs(vals[0]-vals[3]))
        with self.assertRaises(ValueError):alpha_centroid(x,[.3,.1,.4],m,u)
    def test_tsk_zero_width(self):
        rng=np.random.default_rng(1);X=rng.normal(size=(200,4));y=X[:,0]+.1*X[:,1]
        m=LinearTSK().fit(X,y)
        np.testing.assert_allclose(tsk_alpha_predict(m,X[:20],0,5).crisp,m.predict(X[:20])[0],atol=1e-12)

class ProtocolTests(unittest.TestCase):
    def test_missing_and_causality(self):
        x=np.arange(100,dtype=float); a=windowed(x,x)
        x[75:]+=100
        b=windowed(x,x)
        np.testing.assert_array_equal(a[0][:50],b[0][:50])
        np.testing.assert_array_equal(a[2][:50],b[2][:50])
        x[33]=np.nan
        a=windowed(x,x); self.assertTrue(np.isfinite(a[0]).all());self.assertLess(len(a[1]),81)
    def test_chronological_folds(self):
        folds=list(fold_slices(1000));last=0
        for sl in folds:
            self.assertEqual(sl[0].stop,sl[1].start);self.assertEqual(sl[1].stop,sl[2].start)
            self.assertEqual(sl[2].stop,sl[3].start);self.assertGreaterEqual(sl[3].start,last);last=sl[3].stop
        self.assertEqual(last,1000)
    def test_gate_and_quantile(self):
        rng=np.random.default_rng(3);f=rng.normal(size=(100,2));loss=rng.random((100,len(GRID)))
        loss[:,2]=0
        gate=Gate().fit(f,loss)
        self.assertEqual(gate.fixed,GRID[2]);np.testing.assert_equal(gate.choose(f),GRID[2])
        self.assertEqual(finite_quantile([1,2,3,4],.25),4)
    def test_dataset_integrity(self):
        data=Path(__file__).resolve().parents[1]/"data"
        manifest=json.loads((data/"manifest.json").read_text())
        for name,info in manifest.items():
            raw=(data/(name+".csv")).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),info["derived_sha256"])
            self.assertEqual(len(raw.splitlines())-1,info["samples"])
            self.assertEqual(sum(r.endswith(b",") for r in raw.splitlines()[1:]),info["missing"])
    def test_small_end_to_end(self):
        t=np.arange(900);x=np.sin(t*.1)+.3*np.sin(t*.04)
        rows,meta=run_fold([x[:450],x[450:600],x[600:750],x[750:]],seed=12,repeats=1,planes=3)
        self.assertEqual(len(rows),63);self.assertEqual(meta["test_rows"],131)
        self.assertTrue(all(0<=r["calibrated_coverage"]<=1 and r["rmse"]>=0 for r in rows))
        paired=paired_summary([dict(dataset="fixture",fold=1,**r) for r in rows])
        self.assertEqual(len(paired),36)
        self.assertTrue(all(r["paired_runs"]==1 for r in paired))

class ControlTests(unittest.TestCase):
    def test_certificate_and_nonexpansiveness(self):
        for seed in range(8):
            r=bounded_tracking(seed=seed,noise_bound=.1,disturbance_bound=.02)
            self.assertTrue(r["certificate"]["stable"])
            self.assertLess(r["certificate"]["rho"],1)
            for c in r["curves"]:self.assertLess(c["max_bound_violation"],1e-12)
        self.assertFalse(contraction_certificate(b=.9,kmax=8)["stable"])
        with self.assertRaises(ValueError):bounded_tracking(b=.9,kmax=8)
    def test_noiseless_contraction(self):
        r=bounded_tracking(noise_bound=0,disturbance_bound=0)
        self.assertEqual(r["certificate"]["ultimate_bound"],0.)
        for c in r["curves"]:self.assertLess(c["error"][-1],1e-4)

class V2APITests(unittest.TestCase):
    def test_alpha_and_certificate(self):
        c=TestClient(app)
        r=c.post("/api/v2/alpha",json={"planes":17});self.assertEqual(r.status_code,200);self.assertEqual(len(r.json()["alpha"]),17)
        r=c.post("/api/v2/certified-control",json={});self.assertEqual(r.status_code,200);self.assertTrue(r.json()["certificate"]["stable"])
        self.assertEqual(c.post("/api/v2/certified-control",json={"b":.9,"kmax":8}).status_code,422)
    def test_field_artifact(self):
        r=TestClient(app).get("/api/v2/field")
        self.assertEqual(r.status_code,200);self.assertEqual(set(r.json()["metadata"]["sources"]),{"energy","beijing","bike"})

if __name__=="__main__":unittest.main()
