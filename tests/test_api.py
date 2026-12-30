import unittest
from fastapi.testclient import TestClient
from fuzzy_lab.api import app

class APITest(unittest.TestCase):
    def setUp(self):self.c=TestClient(app)
    def test_home(self):
        r=self.c.get('/');self.assertEqual(r.status_code,200);self.assertIn('Uncertainty, quantified',r.text)
        self.assertEqual(self.c.get('/assets/app.js').status_code,200)
        self.assertEqual(self.c.get('/assets/secret').status_code,404)
    def test_health(self):self.assertEqual(self.c.get('/health').json()['status'],'ok')
    def test_research(self):
        r=self.c.post('/api/research',json={'repeats':1});self.assertEqual(r.status_code,200);self.assertIn('test',r.json())
    def test_invalid(self):
        self.assertEqual(self.c.post('/api/research',json={'repeats':31}).status_code,422)
        self.assertEqual(self.c.post('/api/research',json={'series':[1,2]}).status_code,422)
        self.assertEqual(self.c.post('/api/probe',json={'method':'not-a-method'}).status_code,422)
    def test_probe(self):self.assertEqual(len(self.c.post('/api/probe',json={}).json()['bands']),3)
    def test_control(self):self.assertEqual(self.c.post('/api/control',json={}).status_code,200)
