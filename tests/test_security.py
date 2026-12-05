"""Security findings engine."""
import unittest

from core.security import compute
from core.store import Bus, Store


class _FakeStore:
    def __init__(self, devices=None, router=None, posture=None, baseline=1, last_scan=10**12):
        self.devices = devices or {}
        self.data = {
            "router": router or {},
            "posture": posture or {},
            "baseline": baseline,
            "lastScan": last_scan,
        }


class SecurityTests(unittest.TestCase):
    def test_risky_postgres_port(self):
        store = _FakeStore(devices={
            "d1": {
                "id": "d1", "name": "DB box", "ip": "192.168.1.10", "online": True,
                "ports": [5432], "type": "computer", "firstSeen": 0, "acknowledged": True,
            }
        })
        findings, score, grade = compute(store, {"gateway": "192.168.1.1", "dns": ["192.168.1.1"]})
        self.assertTrue(any(f["id"] == "port-d1-5432" for f in findings))
        self.assertLess(score, 100)
        self.assertIn(grade, list("ABCDF"))

    def test_firewall_off_finding(self):
        store = _FakeStore(
            devices={"me": {"id": "me", "name": "Host", "ip": "192.168.1.2", "online": True,
                            "ports": [], "type": "computer", "isSelf": True, "firstSeen": 0}},
            posture={"platform": "linux", "label": "This computer", "firewall": False, "listening": []},
        )
        findings, _, _ = compute(store, {"gateway": "192.168.1.1", "dns": [], "hostLabel": "This computer"})
        self.assertTrue(any(f["id"] == "host-firewall" for f in findings))

    def test_mac_only_sip_finding(self):
        store = _FakeStore(
            devices={"me": {"id": "me", "name": "Mac", "ip": "192.168.1.2", "online": True,
                            "ports": [], "type": "computer", "isSelf": True, "firstSeen": 0}},
            posture={"platform": "darwin", "label": "This Mac", "firewall": True,
                     "sip": False, "filevault": True, "gatekeeper": True, "listening": []},
        )
        findings, _, _ = compute(store, {"gateway": "192.168.1.1", "dns": [], "platform": "darwin"})
        self.assertTrue(any(f["id"] == "mac-sip" for f in findings))

        store.data["posture"]["platform"] = "linux"
        findings2, _, _ = compute(store, {"gateway": "192.168.1.1", "dns": [], "platform": "linux"})
        self.assertFalse(any(f["id"] == "mac-sip" for f in findings2))

    def test_clean_network_scores_high(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Bus(), path=os.path.join(tmp, "state.json"))
            findings, score, grade = compute(store, {"gateway": "192.168.1.1", "dns": ["192.168.1.1"]})
        self.assertEqual(findings, [])
        self.assertEqual(score, 100)
        self.assertEqual(grade, "A")


if __name__ == "__main__":
    unittest.main()
