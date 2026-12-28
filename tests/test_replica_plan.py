import unittest
from datetime import datetime, timezone
from provisioning.replica_plan import plan

class ReplicaTests(unittest.TestCase):
    def setUp(self):
        self.policy=dict(primary="primary",destination="replica",revision="abc123",max_backup_age_seconds=60)
        self.backup=dict(sha256="a"*64,restore_verified=True,client_proof="verified",created_at="2026-01-01T00:00:00Z")
        self.now=datetime(2026,1,1,0,0,30,tzinfo=timezone.utc)
    def test_valid_is_plan_only(self):
        p=plan(self.policy,self.backup,self.now)
        self.assertEqual(p["blockers"],[])
        self.assertFalse(p["execution_supported"])
    def test_stale_primary_and_unverified_block(self):
        self.policy["destination"]="primary"
        self.backup["created_at"]="2025-12-31T23:00:00Z"
        self.backup["restore_verified"]=False
        self.assertEqual(len(plan(self.policy,self.backup,self.now)["blockers"]),3)
    def test_invalid_timestamp(self):
        self.backup["created_at"]="invalid"
        self.assertIn("Backup timestamp invalid",plan(self.policy,self.backup,self.now)["blockers"])
