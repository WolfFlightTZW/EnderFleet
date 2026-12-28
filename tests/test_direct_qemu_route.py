import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from app import create_app, TOKEN


class QemuRouteTests(unittest.TestCase):
    def test_scoped_preview_execute_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            config=root/"labs.json"
            config.write_text(json.dumps({"demo-guest":{"provider":"qemu"}}))
            with patch.dict("os.environ",{"ENDERFLEET_DIRECT_LABS":str(config)}), patch("direct_lab_view.QemuLab") as cls:
                lab=cls.return_value
                lab.inspect.return_value={"state":"running","uuid":"synthetic-uuid"}
                lab.execute.return_value={"state":"stopped","uuid":"synthetic-uuid"}
                client=create_app(root/"salt",root/"auth").test_client()
                base="http://127.0.0.1:8765"
                headers={"Origin":base,"X-Fleet-Token":TOKEN}
                preview={"target":"demo-guest","operation":"standby","action":"preview"}
                with client.session_transaction(base_url=base) as session:
                    session["user"]=True
                    session["role_session"]="synthetic-session"
                def post(data):
                    return client.post("/api/direct-labs",base_url=base,headers=headers,json=data)
                self.assertEqual(post(dict(preview,target="unknown")).status_code,403)
                result=post(preview)
                self.assertTrue(result.json["allowed"])
                execute=dict(preview,action="execute",approval=result.json["approval"],confirm="demo-guest")
                self.assertEqual(post(execute).status_code,200)
                lab.execute.assert_called_once_with("standby",{"state":"running","uuid":"synthetic-uuid"})
                self.assertEqual(post(execute).status_code,403)
                lab.inspect.return_value={"state":"unknown"}
                self.assertFalse(post(preview).json["allowed"])


if __name__=="__main__":
    unittest.main()
