import json
import re
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import http.cookiejar
from pathlib import Path
from werkzeug.serving import make_server
from app import create_app

class HttpSmoke(unittest.TestCase):
    def test_real_loopback_setup_and_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"master").write_text("publish_port: 4505")
            (root/"roster").write_text("example: {host: example.invalid}")
            with socket.socket() as s:
                s.bind(("127.0.0.1",0))
                port=s.getsockname()[1]
            app=create_app(root,root/"auth",port)
            server=make_server("127.0.0.1",port,app,threaded=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            base=f"http://127.0.0.1:{port}"
            client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            try:
                with self.assertRaises(urllib.error.HTTPError) as err:
                    client.open(base+"/api/discovery")
                self.assertEqual(err.exception.code,401)
                page=client.open(base+"/auth").read()
                csrf=re.search(rb'name="csrf" value="([^"]+)"',page)[1].decode()
                from urllib.parse import urlencode
                req=urllib.request.Request(base+"/auth",
                    data=urlencode(dict(csrf=csrf,password="synthetic-http-password")).encode(),
                    headers={"Origin":base})
                self.assertIn(b"Salt environment",client.open(req).read())
                inventory=json.load(client.open(base+"/api/discovery"))
                self.assertEqual(inventory["targets"],[{"id":"example","transport":"salt-ssh"}])
                req=urllib.request.Request(base+"/api/ping",data=b"{}",
                    headers={"Origin":"http://example.invalid","Content-Type":"application/json"})
                with self.assertRaises(urllib.error.HTTPError) as err:
                    client.open(req)
                self.assertEqual(err.exception.code,403)
            finally:
                server.shutdown()
                thread.join(timeout=3)
                server.server_close()
