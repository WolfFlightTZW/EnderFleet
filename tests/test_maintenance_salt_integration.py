"""Opt-in real Salt local test. All files and Salt runtime data stay in a temp root."""
import hashlib,json,os,shutil,subprocess,tempfile,time,unittest
from pathlib import Path
from maintenance_worker import Ledger,tick,verify_revision,approved_state
from maintenance_schedule import build_plan
from orchestrator_schedules import Schedules,executable_jobs

@unittest.skipUnless(os.environ.get('ENDERFLEET_TEST_LOCAL_SALT')=='1','opt-in local Salt')
class LocalSaltIntegration(unittest.TestCase):
    def test_reviewed_scheduled_state(self):
        from maintenance_worker import salt_states
        with tempfile.TemporaryDirectory(prefix='ef-schedule-salt-') as td:
            root=Path(td).resolve();cfg=root/'config';cfg.mkdir();states=root/'states';states.mkdir()
            output=root/'result';sls=states/'fixture.sls'
            sls.write_text(json.dumps({'fixture':{'file.managed':[{'name':str(output)},
                {'contents':'synthetic schedule proof'}]}}))
            (cfg/'master').write_text('file_roots:\n  base:\n    - '+str(states)+'\n')
            (cfg/'minion').write_text('root_dir: '+str(root)+'\nid: local\nfile_client: local\nfile_roots:\n  base:\n    - '+str(states)+
                '\ncachedir: '+str(root/'cache')+'\npki_dir: '+str(root/'pki')+
                '\nsock_dir: '+str(root/'sock')+'\nlog_file: '+str(root/'salt.log')+'\n')
            digest=hashlib.sha256(sls.read_bytes()).hexdigest()
            rule=dict(revision=digest,sha256=digest,sls_path=str(sls),approved=True,
                      transport='local',expires=time.time()+600)
            policy={'targets':{'local':{'fixture':rule}}}
            store=Schedules(str(root/'schedules.db'));ledger=Ledger(str(root/'runs.db'))
            now=time.time();plan=build_plan('local','fixture',digest,{'kind':'delay','seconds':1},
                'controller',{'os_family':'unknown'},now)
            ident=store.save(plan,'operator')
            # The isolated local adapter is invoked only with the exact registered SLS.
            jobs=executable_jobs(store,policy['targets'],now)['jobs']
            for job in jobs.values():
                approved_state(job,policy);verify_revision(cfg,job,policy)
            errors=[]
            def runner(*args,**kwargs):
                p=subprocess.run(*args,**kwargs)
                if p.returncode:errors.append(('salt-exit',p.returncode,p.stderr[-1200:],p.stdout[-1200:]))
                return p
            def execute(job,test):
                try:return salt_states(cfg,'local','local','fixture',test,runner)
                except ValueError as exc:
                    errors.append(str(exc))
                    raise
            result=tick({'jobs':jobs},ledger,execute,now+1)
            self.assertEqual(result[0][1],'verified',(result,errors))
            self.assertEqual(output.read_text().strip(),'synthetic schedule proof')
            self.assertEqual(tick({'jobs':jobs},ledger,execute,now+2),[])
            store.cancel(ident,1);self.assertEqual(executable_jobs(store,policy['targets'],now)['jobs'],{})
            store.close();ledger.close()
