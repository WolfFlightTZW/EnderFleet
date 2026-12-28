import unittest
from datetime import datetime, timezone, timedelta
from provisioning.dr_evidence import validate, readiness

class EvidenceTests(unittest.TestCase):
    def record(self):
        return dict(target="demo",revision="abc123",scope="replica",result="passed",
                    tested_at=(datetime.now(timezone.utc)-timedelta(seconds=60)).isoformat(),
                    recovery_seconds=45,backup_age_seconds=120,client_proof="verified",
                    backup_sha256="a"*64)
    def test_classification(self):
        r=self.record()
        self.assertEqual(readiness(None,300),"never-tested")
        self.assertEqual(readiness(r,300),"verified-replica")
        self.assertEqual(readiness(r,30),"stale")
        r["result"]="failed"
        self.assertEqual(readiness(r,300),"failed")
    def test_no_fake_pass(self):
        r=self.record();r["client_proof"]="not-tested"
        with self.assertRaises(ValueError): validate(r)
        r=self.record();r["backup_sha256"]="bad"
        with self.assertRaises(ValueError): validate(r)