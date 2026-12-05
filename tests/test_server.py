"""HTTP API guardrails (no full browser needed)."""
import json
import threading
import unittest
from http.client import HTTPConnection
from unittest import mock

from core.server import serve


class _MiniApp:
    def __init__(self):
        self.bus = mock.Mock()
        self.bus.subscribe.return_value = mock.Mock(get=mock.Mock(side_effect=TimeoutError))
        self.bus.unsubscribe = mock.Mock()
        self.store = mock.Mock()
        self.store.settings = {"theme": "dark"}
        self.store.save = mock.Mock()
        self.media = None
        self.tools = mock.Mock()

    def public_state(self):
        return {"devices": [], "settings": self.store.settings, "network": {}, "findings": [],
                "score": 100, "grade": "A", "scan": {"running": False}, "types": {}, "shares": [],
                "events": [], "router": {}, "posture": {}, "lastScan": None}

    def start_scan(self, reason="manual"):
        return True

    def recompute_findings(self):
        pass


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = _MiniApp()
        # Bind an ephemeral port
        cls.httpd = serve(cls.app, 0, bind="127.0.0.1")
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _conn(self):
        return HTTPConnection("127.0.0.1", self.port, timeout=3)

    def test_index_injects_token(self):
        c = self._conn()
        c.request("GET", "/", headers={"Host": f"127.0.0.1:{self.port}"})
        r = c.getresponse()
        body = r.read().decode()
        self.assertEqual(r.status, 200)
        self.assertIn('name="sensei-token"', body)
        self.assertNotIn("__SENSEI_TOKEN__", body)
        c.close()

    def test_api_requires_token(self):
        c = self._conn()
        c.request("GET", "/api/state", headers={"Host": f"127.0.0.1:{self.port}"})
        r = c.getresponse()
        self.assertEqual(r.status, 401)
        r.read()
        c.close()

    def test_api_with_token_from_page(self):
        c = self._conn()
        c.request("GET", "/", headers={"Host": f"127.0.0.1:{self.port}"})
        html = c.getresponse().read().decode()
        c.close()
        # Extract token
        import re
        m = re.search(r'name="sensei-token"\s+content="([^"]+)"', html) or re.search(
            r'content="([^"]+)"\s+name="sensei-token"', html)
        self.assertTrue(m, "sensei-token meta missing from index")
        token = m.group(1)
        c = self._conn()
        c.request("GET", "/api/state", headers={
            "Host": f"127.0.0.1:{self.port}",
            "X-Sensei-Token": token,
        })
        r = c.getresponse()
        self.assertEqual(r.status, 200)
        data = json.loads(r.read().decode())
        self.assertEqual(data["grade"], "A")
        c.close()

    def test_bad_host_rejected(self):
        c = self._conn()
        c.request("GET", "/", headers={"Host": "evil.example:8765"})
        r = c.getresponse()
        self.assertEqual(r.status, 403)
        r.read()
        c.close()


if __name__ == "__main__":
    unittest.main()
