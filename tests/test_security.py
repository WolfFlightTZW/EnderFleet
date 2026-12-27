import re
import tempfile
import unittest
from pathlib import Path
from app import create_app
import app as entry


class SecurityTests(unittest.TestCase):
    def test_startup_role_token_and_headers(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "master").write_text("publish_port: 4505")
            app = create_app(root, root / "auth")
            c = app.test_client()
            base = "http://127.0.0.1:8765"
            page = c.get("/auth", base_url=base)
            csrf = re.search(rb'name="csrf" value="([^"]+)"', page.data)[1].decode()
            self.assertEqual(c.post("/auth", base_url=base, headers={"Origin": "http://example.invalid"},
                                    data={"csrf": csrf, "password": "synthetic-test-password"}).status_code, 403)
            self.assertEqual(c.post("/auth", base_url=base, headers={"Origin": base},
                                    data={"csrf": csrf, "password": "synthetic-test-password"}).status_code, 302)
            roles = c.get("/roles", base_url=base)
            self.assertEqual(roles.status_code, 200)
            self.assertIn(entry.TOKEN.encode(), roles.data)
            self.assertEqual(roles.headers["X-Frame-Options"], "DENY")
            self.assertEqual(roles.headers["Cache-Control"], "no-store")
            self.assertEqual(c.get("/", base_url="http://example.invalid:8765").status_code, 403)
            self.assertEqual(c.post("/api/console", base_url=base, headers={"Origin": base},
                                    json={}).status_code, 403)
            self.assertEqual(c.post("/api/console", base_url=base,
                                    headers={"Origin": "http://example.invalid", "X-Fleet-Token": entry.TOKEN},
                                    json={}).status_code, 403)