import unittest
from app import create_app
import tempfile
from pathlib import Path

class EntryTests(unittest.TestCase):
    def test_entry_auth(self):
        with tempfile.TemporaryDirectory() as d:
            app=create_app(Path(d)/'missing',Path(d)/'auth')
            c=app.test_client()
            self.assertEqual(c.get('/console',base_url='http://127.0.0.1:8765').status_code,302)
            self.assertEqual(c.get('/api/provider-fixture',base_url='http://127.0.0.1:8765').status_code,401)
    def test_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            app=create_app(Path(d)/'missing',Path(d)/'auth')
            c=app.test_client()
            with c.session_transaction(base_url='http://127.0.0.1:8765') as s:s['user']=True;s['role_session']='test'
            r=c.get('/api/provider-fixture',base_url='http://127.0.0.1:8765')
            self.assertEqual(r.status_code,200)
            self.assertTrue(r.json['synthetic'])
            self.assertFalse(r.json['execution_supported'])
            self.assertEqual(r.json['status'],'standby')
