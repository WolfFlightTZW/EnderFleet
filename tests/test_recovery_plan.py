import base64
import hashlib
import tempfile
import unittest
from pathlib import Path
from provisioning.recovery_workflow import execute
from provisioning.post_restore import converged
from providers.fixture import FixtureProvider
from provisioning.reconcile import reconcile_guest
from provisioning.recovery import recovery_plan

class FakeProvider:
    def __init__(self):
        self.current = dict(state="absent", vagrant=True, virtualbox=True,
            sha256="a"*64, project_exists=False, inventory_verified=True,
            matching_guests=0, cpu=4, free_memory_mib=8192,
            free_disk_gib=100, registered=True)
    def inspect(self, policy):
        return dict(self.current)
    def create(self, policy, plan):
        self.current.update(state="running", uuid="replacement")
        return dict(self.current)
    def host_identity(self, policy, uid):
        return dict(uuid=uid, public_key="ssh-ed25519 "+base64.b64encode(b"fixture").decode())

class FakeSalt:
    def __init__(self):
        self.restored = None
    def enroll(self, *args): return True
    def ping(self, *args): return True
    def preview(self, *args): return dict(valid=True, changes=0, fingerprint="fixture-preview")
    def apply(self, *args): return True
    def restore(self, policy, uid, data, checksum):
        self.restored = data
        return dict(verified=hashlib.sha256(data).hexdigest()==checksum)
    def post_preview(self, *args): return dict(valid=True, changes=0)
    def verify(self, *args): return dict(healthy=True, digest="fixture-digest", row_count=3)

class RecoveryTests(unittest.TestCase):
    def test_provider_readiness_is_explicit(self):
        policy=dict(lifecycle='running',sha256='a'*64)
        observed=dict(state='absent',provider_ready=True,sha256='a'*64)
        backup=dict(sha256='b'*64,restore_verified=True)
        self.assertNotIn('Provider unavailable',recovery_plan(policy,observed,'original',backup)['blockers'])
        observed['provider_ready']=False
        self.assertIn('Provider unavailable',recovery_plan(policy,observed,'original',backup)['blockers'])

    def test_mocked_recovery_uses_archive(self):
        with tempfile.TemporaryDirectory() as d:
            archive=Path(d)/"fixture.dump"
            data=b"PGDMP-synthetic-archive"
            archive.write_bytes(data)
            policy=dict(target="demo",original_uuid="original",role="database",
                sha256="a"*64,lifecycle="running",cpus=2,memory_mib=2048,disk_gib=40)
            backup=dict(sha256=hashlib.sha256(data).hexdigest(),restore_verified=True,
                application_digest="fixture-digest",row_count=3)
            provider=FakeProvider()
            salt=FakeSalt()
            r=execute(policy,archive,backup,provider,salt,{})
            self.assertEqual(r["state"],"awaiting-replacement")
            r=execute(policy,archive,backup,provider,salt,{"replace":r["plan"]["plan_digest"]})
            self.assertEqual(r["state"],"replacement-created")
            def step(approvals):
                nonlocal r
                r=execute(policy,archive,backup,provider,salt,approvals,r["receipt"])
            step({})
            self.assertEqual(r["state"],"awaiting-enrollment")
            step({"enroll":r["approval_digest"]})
            self.assertEqual(r["state"],"enrolled")
            step({})
            self.assertEqual(r["state"],"awaiting-apply")
            step({"apply":r["approval_digest"]})
            self.assertEqual(r["state"],"role-applied")
            step({})
            self.assertEqual(r["state"],"awaiting-restore")
            step({"restore":r["approval_digest"]})
            self.assertEqual(r["state"],"restored")
            step({})
            self.assertEqual(r["state"],"post-restored")
            step({})
            self.assertEqual(r["state"],"complete")
            self.assertEqual(salt.restored,data)
            archive.write_bytes(b"changed")
            step({})
            self.assertEqual(r["state"],"blocked-or-failed")
    def test_fixture_is_read_only(self):
        p=FixtureProvider({"demo":{"state":"absent","provider_available":True}})
        self.assertEqual(p.call("inspect",{"id":"demo"})["state"],"absent")
        with self.assertRaises(ValueError): p.call("create",{"id":"demo"})
    def test_nonconverged(self):
        self.assertFalse(converged({"state":{"result":None,"changes":{}}}))
        self.assertTrue(converged({"state":{"result":True,"changes":{}}}))
