import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from scheduled_policy import Queue, due_time

class ScheduledTests(unittest.TestCase):
    def test_timezones_and_bounds(self):
        self.assertEqual(due_time({"kind":"delay","seconds":3600},100),3700)
        self.assertEqual(due_time({"kind":"at","time":"1970-01-01T01:01:40+00:00"},100),3700)
        with self.assertRaises(ValueError): due_time({"kind":"at","time":"1970-01-01T01:01:40"},100)
        with self.assertRaises(ValueError): due_time({"kind":"delay","seconds":-1},100)
        self.assertEqual(due_time({"kind":"weekly","zone":"UTC","weekday":3,"hour":1,"minute":0},100),3600)

    def test_persist_cancel_skip_and_revalidate(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"queue.db"; q=Queue(path)
            job=q.enqueue("web-a","file","rev1","operator",{"kind":"delay","seconds":60},100)
            q.close(); q=Queue(path)
            self.assertEqual(q.list()[0]["id"],job)
            q.cancel(job,"operator",110)
            q.enqueue("web-a","file","rev1","operator",{"kind":"delay","seconds":60},120)
            calls=[]
            q.run_due(lambda *a:dict(revision="rev2",authorized=True,available=True,drift=True),
                lambda *a:None,lambda *a:calls.append(a),lambda *a:True,200)
            self.assertEqual(q.list()[0]["status"],"blocked")
            self.assertFalse(calls); q.close()

    def test_scoped_apply_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            q=Queue(Path(d)/"q"); calls=[]; drift=[True]
            current=lambda *a:dict(revision="rev1",authorized=True,available=True,drift=drift[0])
            preview=lambda t,s:dict(target=t,state=s,revision="rev1",safe=True)
            def apply(*a): calls.append(a); drift[0]=False
            for n in range(2):
                q.enqueue("web-a","file","rev1","operator",{"kind":"delay","seconds":1},100+n*2)
                q.run_due(current,preview,apply,lambda *a:not drift[0],102+n*2)
            self.assertEqual(len(calls),1)
            self.assertEqual(q.list()[0]["status"],"skipped"); q.close()
