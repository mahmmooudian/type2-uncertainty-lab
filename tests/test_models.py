import unittest
import numpy as np
from fuzzy_lab.model import FuzzyTSK,gaussian_bounds
from fuzzy_lab.experiments import generate,compare,simulate_control
from fuzzy_lab.timeseries import mackey_glass,windows,LinearTSK,run_research,causal_roughness,AdaptiveWidth

class Models(unittest.TestCase):
    def test_membership_contains_nominal(self):
        x=np.linspace(-2,2,201);l,u=gaussian_bounds(x,.1,.3,.4);n,_=gaussian_bounds(x,.1,.3,0)
        self.assertTrue(np.all(l<=n));self.assertTrue(np.all(n<=u));self.assertTrue(np.all(u<=1))
    def test_membership_width_monotonic(self):
        x=np.linspace(-2,2,201);a,b=gaussian_bounds(x,0,1,.1);c,d=gaussian_bounds(x,0,1,.5)
        self.assertTrue(np.all(c<=a));self.assertTrue(np.all(d>=b))
    def test_mackey_glass_split(self):
        a=mackey_glass();self.assertEqual(len(a),6000);self.assertTrue(np.isfinite(a).all())
        self.assertAlmostEqual(a[1000:4000].std(),.2258,delta=.003)
        x,y=windows(a[1000:4000]);self.assertEqual(x.shape,(2981,4));self.assertEqual(len(y),2981)
        np.testing.assert_equal(x[0],a[[1018,1012,1006,1000]]);self.assertEqual(y[0],a[1019])
    def test_clean_target_not_sensor(self):
        a=np.arange(100,dtype=float);x,y=windows(a+10,a)
        self.assertEqual(x[0,0],28);self.assertEqual(y[0],19)
    def test_linear_tsk(self):
        a=mackey_glass(600);X,y=windows(a[200:]);m=LinearTSK().fit(X,y)
        self.assertEqual(m.coefficients.shape,(16,5))
        p,l,u=m.predict(X[:25],0);np.testing.assert_equal(p,l);np.testing.assert_equal(l,u)
        a,b,c=m.predict(X[:25],.2,'km');d,e,f=m.predict(X[:25],.2,'ekm')
        np.testing.assert_allclose(a,d,atol=1e-11);np.testing.assert_allclose(b,e,atol=1e-11);np.testing.assert_allclose(c,f,atol=1e-11)
    def test_nested_prediction(self):
        a=mackey_glass(550);X,y=windows(a[100:]);m=LinearTSK().fit(X,y)
        p,l,u=m.predict(X[:60],.1);q,lo,hi=m.predict(X[:60],.4)
        self.assertTrue(np.all(lo<=l+1e-12));self.assertTrue(np.all(hi>=u-1e-12))
        self.assertTrue(np.all((q>=lo)&(q<=hi)))
    def test_causal_features(self):
        a=np.arange(50,dtype=float)**2; r=causal_roughness(a)
        b=a.copy();b[19:]+=1000
        self.assertEqual(r[0],causal_roughness(b)[0])
        self.assertEqual(len(r),len(windows(a)[0]))
    def test_adaptive_mapping(self):
        levels=(0,.1,.2);c={0:[np.zeros(10)],.1:[np.full(10,.1)],.2:[np.full(10,.3)]}
        a=AdaptiveWidth(levels).fit(c,{0:0,.1:.05,.2:.2});w,n=a.choose(np.array([0,.09,.31]))
        np.testing.assert_equal(w,[0,.05,.2])
    def test_research_protocol(self):
        r=run_research(repeats=1)
        self.assertEqual(r['metadata']['train_windows'],2981)
        self.assertEqual(r['metadata']['test_windows'],981)
        self.assertEqual(len(r['validation_runs']),66)
        self.assertEqual(len(r['test_runs']),36)
        self.assertEqual(len(r['selected_widths']),6)
        for row in r['selected_widths']:
            best=min((x for x in r['validation'] if x['noise']==row['noise']),key=lambda x:(x['rmse'],x['width']))
            self.assertEqual(best['width'],row['width'])
        self.assertTrue(all(x['ci95'] is None for x in r['paired']))
    def test_fuzzy_model_modes(self):
        X,y,Xt,yt=generate(train=100,test=20);m=FuzzyTSK().fit(X,y)
        t,*_=m.predict(Xt,'t1');p,a,b,_=m.predict(Xt,'it2',0)
        np.testing.assert_allclose(t,p,atol=1e-12)
        for kind in ('it2','gt2'):
            p,a,b,_=m.predict(Xt,kind,.3);self.assertTrue(np.all(a<=p));self.assertTrue(np.all(p<=b))
    def test_custom_comparison(self):
        X,y,Xt,yt=generate(train=100,test=20);r=compare(X,y,repeats=1,noise_levels=(0,.4))
        self.assertEqual(len(r['summary']),8)
    def test_control(self):
        r=simulate_control(steps=50)
        self.assertEqual(len(r['reference']),50)
        np.testing.assert_allclose(r['curves'][1]['state'],r['curves'][2]['state'],atol=1e-11)
        self.assertTrue(all(0<=v<=1 for c in r['curves'] for v in c['action']))
