import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from flask import Flask, session, abort
from provisioning import minion_roles as m

class RoleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/'fleet-role-registry.yml').write_text('node-a: [web_role]\n')
        self.found={'targets':[{'id':'node-a','transport':'salt-minion'}],'duplicates':[]}
        self.p=patch.object(m,'discover',return_value=self.found); self.p.start();self.addCleanup(self.p.stop)
        self.calls=[]
        def run(c,t,r,test):
            self.calls.append(test)
            return dict(returncode=0,stdout=json.dumps({t:{'file':{'result':None if test else True,'changes':{}}}}),stderr='')
        self.q=patch.object(m,'run',side_effect=run);self.q.start();self.addCleanup(self.q.stop)
        app=Flask(__name__);app.secret_key='synthetic-test-only'
        m.install(app,self.root,lambda:None,"synthetic-csrf")
        self.client=app.test_client()
        with self.client.session_transaction() as s:s['user']=True;s['role_session']='test-session'
    def post(self,**d):return self.client.post('/api/minion-role',json=d)
    def preview(self):return self.post(action='preview',target='node-a',role='web_role').json['approval']
    def apply(self,token,**kw):
        d=dict(action='apply',target='node-a',role='web_role',confirm='node-a',approval=token);d.update(kw);return self.post(**d)
    def test_once(self):
        t=self.preview();self.assertEqual(self.calls,[True])
        self.assertTrue(self.apply(t).json['success']);self.assertEqual(self.calls,[True,False])
        self.assertEqual(self.apply(t).status_code,403)
    def test_wrong_role(self):self.assertEqual(self.post(action='preview',target='node-a',role='other').status_code,403)
    def test_wrong_target(self):self.assertEqual(self.apply(self.preview(),target='node-b',confirm='node-b').status_code,403)
    def test_session(self):
        t=self.preview()
        with self.client.session_transaction() as s:s['role_session']='different'
        self.assertEqual(self.apply(t).status_code,403)
    def test_expired(self):
        t=self.preview()
        with patch.object(m.time,'monotonic',return_value=float('inf')):self.assertEqual(self.apply(t).status_code,403)
    def test_duplicate(self):
        self.found['duplicates']=['node-a']
        self.assertEqual(self.post(action='preview',target='node-a',role='web_role').status_code,403)
    def test_failed(self):
        self.assertFalse(m.valid(dict(returncode=0,stdout='not json'),'node-a',True))
        self.assertFalse(m.valid(dict(returncode=0,stdout='{"node-a":{}}'),'node-a',True))
    def test_signed_out(self):
        with self.client.session_transaction() as s:s.clear()
        self.assertEqual(self.post(action='preview',target='node-a',role='web_role').status_code,401)
if __name__=='__main__':unittest.main()
