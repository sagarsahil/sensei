"""Portable discovery helpers."""
import unittest
from unittest import mock

from core import discovery


class DiscoveryTests(unittest.TestCase):
    def test_port_name(self):
        self.assertEqual(discovery.port_name(22), "SSH")
        self.assertEqual(discovery.port_name(8060), "Roku ECP")
        self.assertEqual(discovery.port_name(65000), "")

    def test_scan_ports_localhost_closed(self):
        # High unused port on loopback should be closed quickly
        found = discovery.scan_ports(["127.0.0.1"], [1], timeout=0.2, workers=2)
        self.assertEqual(found["127.0.0.1"], [])

    def test_banner_empty_on_closed(self):
        self.assertEqual(discovery.banner("127.0.0.1", 1, timeout=0.2), "")

    def test_ssdp_search_returns_dict(self):
        # Extremely short timeout; should not raise
        result = discovery.ssdp_search(seconds=0.05)
        self.assertIsInstance(result, dict)

    def test_upnp_description_bad_url(self):
        self.assertIsNone(discovery.upnp_description("http://127.0.0.1:1/missing.xml"))

    def test_platform_wrappers_exist(self):
        for name in ("network_info", "ping", "arp_table", "mdns_service_types", "mdns_browse"):
            self.assertTrue(callable(getattr(discovery, name)))

    def test_ping_sweep_emptyish(self):
        # /32 has no hosts(); /31 has one usable depending on Python — use tiny mocked ping
        with mock.patch.object(discovery, "ping", return_value=1.2):
            # 192.168.0.0/30 -> hosts .1 and .2
            out = discovery.ping_sweep("192.168.0.0/30", workers=2)
        self.assertEqual(out.get("192.168.0.1"), 1.2)
        self.assertEqual(out.get("192.168.0.2"), 1.2)


if __name__ == "__main__":
    unittest.main()
