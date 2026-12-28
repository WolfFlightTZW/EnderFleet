import json
import tempfile
import time
import unittest
from pathlib import Path
from poll_worker import Worker,validate,persisted,record_beacon

class PollTests(unittest.TestCase):
    def test_limits(self):
        for policy in ({"workers":0},{"fleet":{"service":1}},
                       {"devices":{"a":{"states":{"x":{"kind":"service","service":"x;id"}}}}}):
            with self.assertRaises(ValueError): validate(policy)

    def test_persistence_standby_and_beacon(self):
        with tempfile.TemporaryDirectory() as root:
            db=str(Path(root)/"checks.sqlite"); calls=[]
            p={"workers":1,"devices":{"a":{"states":{"s":{"kind":"service","service":"demo"}}},
                                       "idle":{"standby":True}}}
            inv=lambda _:{"targets":[{"id":"a","transport":"salt-ssh"},{"id":"idle","transport":"salt-minion"}]}
            def query(config,target,transport,state):
                calls.append(target);return {"actual":True,"desired":True,"drift":False}
            w=Worker("fixture",db,p,query,inv)
            for _ in range(30):
                w.tick();time.sleep(.01)
                if len(w.snapshot())==2:break
            self.assertEqual(set(calls),{"a"})
            self.assertFalse(record_beacon(w.db,"salt/beacon/other/service/x",{},{"a"}))
            self.assertTrue(record_beacon(w.db,"salt/beacon/a/service/x",{},{"a"}))
            w.close()
            self.assertEqual(len(persisted(db)),2)

    def test_failure_backoff(self):
        with tempfile.TemporaryDirectory() as root:
            w=Worker("fixture",str(Path(root)/"db"),{"devices":{"a":{}}},
                lambda *a:(_ for _ in ()).throw(TimeoutError()),
                lambda _:{"targets":[{"id":"a","transport":"salt-ssh"}]})
            for _ in range(30):
                w.tick();time.sleep(.01)
                if w.snapshot():break
            row=w.snapshot()[0]
            self.assertEqual(row["error"],"TimeoutError")
            self.assertGreaterEqual(row["next"]-row["checked"],120)
            w.close()
