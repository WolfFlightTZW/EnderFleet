import unittest
from remediation_lab import reconcile

class RemediationTests(unittest.TestCase):
    def test_dispositions_and_exact_scope(self):
        for mode,expected,count in (("defer","logged",0),("recommended","recommendation",0),
                                    ("active immediate","verified",1),("scheduled","queue-required",0)):
            rule=dict(mode=mode,revision="r1",approval="review",expires=1000,
                      action="restore-file",attempts=2)
            policy={"targets":{"web-a":{"file":rule}}}
            changed=[]; audit=[]
            observe=lambda *a:dict(known=True,drift=not changed)
            preview=lambda t,s:dict(target=t,state=s,revision="r1",safe=True,action="restore-file")
            result=reconcile(policy,"web-a","file","r1",observe,preview,
                lambda *a:changed.append(a),lambda *a:bool(changed),audit.append,100)
            self.assertEqual(result["result"],expected)
            self.assertEqual(len(changed),count)
            self.assertEqual(len(audit),1)
            if changed:
                again=reconcile(policy,"web-a","file","r1",observe,preview,
                    lambda *a:changed.append(a),lambda *a:True,audit.append,100)
                self.assertEqual(again["result"],"converged")
                self.assertEqual(len(changed),1)

    def test_wrong_target_preview_blocked(self):
        p={"targets":{"a":{"file":dict(mode="active immediate",revision="r1",
            approval="review",expires=1000,action="restore-file",attempts=1)}}}
        calls=[]
        e=reconcile(p,"a","file","r1",lambda *a:dict(known=True,drift=True),
            lambda *a:dict(target="b",state="file",revision="r1",safe=True,action="restore-file"),
            lambda *a:calls.append(a),lambda *a:True,lambda *a:None,100)
        self.assertEqual(e["result"],"blocked"); self.assertFalse(calls)
