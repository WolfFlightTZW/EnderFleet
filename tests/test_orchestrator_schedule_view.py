import hashlib,json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app,TOKEN

class ScheduleRouteTests(unittest.TestCase):
    def test_review_save_edit_cancel_and_reject_reboot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);cfg=root/'salt';cfg.mkdir();states=root/'states';states.mkdir()
            (cfg/'master').write_text('file_roots:\n  base:\n    - '+str(states)+'\n')
            sls=states/'patch.sls';sls.write_text('fixture:\n  test.nop: []\n')
            digest=hashlib.sha256(sls.read_bytes()).hexdigest()
            policy=root/'policy.json';policy.write_text(json.dumps({'targets':{'node':{'patch':{
                'revision':digest,'sha256':digest,'sls_path':str(sls),'approved':True,
                'transport':'salt-ssh','expires':time.time()+3600,'site':'site-a'}}}}));policy.chmod(0o600)
            env={'ENDERFLEET_ORCHESTRATOR_POLICY':str(policy),'ENDERFLEET_ORCHESTRATOR_DB':str(root/'schedules.db')}
            with patch.dict(os.environ,env),patch('orchestrator_schedule_view.inspect',return_value={
                'os_family':'Debian','packages':['cron'],'services':{'cron':True}}):
                client=create_app(cfg,root/'auth').test_client();base='http://127.0.0.1:8765'
                import re
                form=client.get('/auth',base_url=base);csrf=re.search(rb'name="csrf" value="([^"]+)',form.data)[1].decode()
                client.post('/auth',base_url=base,headers={'Origin':base},data={'csrf':csrf,'password':'synthetic-test-password'})
                def post(data):return client.post('/api/orchestrator-schedules',base_url=base,
                    headers={'Origin':base,'X-Fleet-Token':TOKEN},json=data)
                data=dict(action='preview',target='node',state='patch',revision=digest,mode='controller',
                          schedule={'kind':'delay','seconds':60})
                r=post(data);self.assertEqual(r.status_code,200)
                r=post(dict(action='save',approval=r.json['approval'],confirm='node'));self.assertEqual(r.status_code,200)
                row=r.json['schedules'][0];self.assertEqual(len(post(dict(action='list',site='site-a')).json['schedules']),1)
                self.assertEqual(post(dict(data,reboot=True)).status_code,400)
                r=post(dict(data,id=row['id'],version=row['version']));self.assertEqual(r.status_code,200)
                r=post(dict(action='save',approval=r.json['approval'],confirm='node'));row=r.json['schedules'][0]
                self.assertEqual(row['version'],2)
                r=post(dict(action='cancel',id=row['id'],version=row['version']));self.assertFalse(r.json['schedules'][0]['enabled'])
