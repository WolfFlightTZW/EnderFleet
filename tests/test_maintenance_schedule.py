import json
import unittest
import yaml
from maintenance_schedule import capabilities, build_plan, resident_sls, absent_sls
from maintenance_worker import Ledger,tick,approved_state
from orchestrator_schedules import Schedules,executable_jobs
import tempfile,time

class MaintenanceScheduleTests(unittest.TestCase):
    def test_missed_window_and_deduplicated_execution(self):
        with tempfile.TemporaryDirectory() as d:
            ledger=Ledger(d+'/runs.db'); calls=[]
            job=dict(target='host-a',state='patch',revision='rev1',transport='salt-ssh',
                approved=True,enabled=True,expires=time.time()+10000,schedule={'kind':'delay','seconds':60},
                start=100,first_due=160,reboot=False,catchup_seconds=60)
            def execute(j,test):
                calls.append(test);return {'state':{'result':True,'changes':{}}}
            self.assertEqual(tick({'jobs':{'job':job}},ledger,execute,221),[])
            self.assertEqual(calls,[])
            self.assertEqual(tick({'jobs':{'job':job}},ledger,execute,160)[0][1],'verified')
            self.assertEqual(tick({'jobs':{'job':job}},ledger,execute,161),[])
            self.assertEqual(calls,[True,False,True]);ledger.close()

    def test_registry_revision_and_cancel(self):
        with tempfile.TemporaryDirectory() as d:
            store=Schedules(d+'/s.db')
            p=build_plan('host-a','patch','rev1',self.when,'controller',self.facts,100)
            ident=store.save(p,'operator')
            rule={'targets':{'host-a':{'patch':dict(revision='rev1',approved=True,
                expires=1000,transport='salt-ssh')}}}
            jobs=executable_jobs(store,rule['targets'],now=120)['jobs']
            self.assertEqual(len(jobs),1)
            rule['targets']['host-a']['patch']['revision']='rev2'
            self.assertEqual(executable_jobs(store,rule['targets'],now=120)['jobs'],{})
            store.cancel(ident,1)
            self.assertEqual(executable_jobs(store,rule['targets'],now=120)['jobs'],{})
            store.close()

    def setUp(self):
        self.facts=dict(os_family="Arch", init="systemd", packages=[],
                        services={"systemd":True}, runner_verified=True)
        self.when={"kind":"delay","seconds":60}

    def test_controller_needs_no_local_cron(self):
        p=build_plan("host-a","patch","rev1",self.when,"controller",self.facts,100)
        self.assertEqual(p["due"],160)
        self.assertEqual(p["capabilities"]["resident"],[])
        self.assertFalse(p["reboot"])

    def test_arch_cron_does_not_partial_upgrade(self):
        with self.assertRaisesRegex(ValueError,"full system"):
            build_plan("host-a","patch","rev1",self.when,"cron",self.facts,100,prerequisite=True)

    def test_debian_cron_prerequisite_and_scoped_state(self):
        facts=dict(os_family="Debian",init="systemd",packages=[],services={"systemd":True},runner_verified=True)
        p=build_plan("host-a","patch","rev1",self.when,"cron",facts,100,prerequisite=True)
        states=yaml.safe_load(resident_sls(p,facts))
        from maintenance_schedule import owned
        name,_=owned(p)
        self.assertEqual(states[name+"-package"]["pkg.installed"][0]["name"],"cron")
        self.assertIn(name+"-service",states)
        self.assertNotIn("cmd.run",str(states))

    def test_timer_and_unverified_runner(self):
        self.facts.update(packages=["cronie"],services={"cronie":True})
        p=build_plan("host-a","patch","rev1",self.when,"cron",self.facts,100)
        states=yaml.safe_load(resident_sls(p,self.facts))
        self.assertTrue(any("cron.present" in v for v in states.values()))
        self.assertIn("cron.absent",str(yaml.safe_load(absent_sls(p))))
        with self.assertRaises(ValueError):resident_sls(p,{})
        self.assertEqual(capabilities({"os_family":"unknown"})["resident"],[])

    def test_timezone_and_identity(self):
        with self.assertRaises(ValueError):
            build_plan("host; reboot","patch","rev1",self.when,"controller",self.facts,100)
        with self.assertRaises(ValueError):
            build_plan("host-a","patch","rev1",{"kind":"at","time":"2026-12-31T00:00:00"},
                       "controller",self.facts,100)
