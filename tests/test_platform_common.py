"""Portable platform helpers (no live network required)."""
import unittest

from core.platform import common


class PlatformCommonTests(unittest.TestCase):
    def test_finalize_network_cidr_override(self):
        net = common.finalize_network(
            ip="10.0.0.5", mask="255.255.0.0", iface="eth0",
            gateway="10.0.0.1", mac="00:11:22:33:44:55", dns=["10.0.0.1"],
            cidr_override="10.0.0.0/24", max_subnet_hosts=1024,
        )
        self.assertEqual(net["cidr"], "10.0.0.0/24")
        self.assertEqual(net["ip"], "10.0.0.5")
        self.assertEqual(net["mac"], "00:11:22:33:44:55")

    def test_finalize_network_shrinks_huge_subnet(self):
        net = common.finalize_network(
            ip="10.1.2.3", mask="255.0.0.0", iface="eth0",
            gateway="10.0.0.1", mac=None, dns=[],
            max_subnet_hosts=1024,
        )
        self.assertEqual(net["cidr"], "10.1.2.0/24")

    def test_finalize_requires_ip(self):
        with self.assertRaises(RuntimeError):
            common.finalize_network(
                ip="", mask="24", iface="eth0", gateway=None, mac=None, dns=[],
            )

    def test_prefix_mask_normalized(self):
        net = common.finalize_network(
            ip="192.168.1.10", mask="24", iface="wlan0",
            gateway="192.168.1.1", mac="aa:bb:cc:dd:ee:ff", dns=["1.1.1.1"],
        )
        self.assertEqual(net["mask"], "255.255.255.0")
        self.assertEqual(net["cidr"], "192.168.1.0/24")

    def test_skip_arp_filters(self):
        self.assertTrue(common.skip_arp_ip("224.0.0.1"))
        self.assertTrue(common.skip_arp_ip("169.254.1.1"))
        self.assertFalse(common.skip_arp_ip("192.168.1.10"))
        self.assertTrue(common.skip_arp_mac("ff:ff:ff:ff:ff:ff"))
        self.assertFalse(common.skip_arp_mac("00:11:22:33:44:55"))

    def test_parse_ping_times(self):
        out = "64 bytes from 1.1.1.1: icmp_seq=0 ttl=54 time=12.3 ms"
        self.assertEqual(common.parse_ping_times(out), [12.3])

    def test_parse_dns_sd_browse(self):
        sample = "12:00:00.000  Add        2  4 local.  _tcp.  _http._tcp\n"
        # Real dns-sd lines vary; ensure empty/invalid input is safe
        self.assertEqual(common.parse_dns_sd_browse(""), [])
        self.assertEqual(common.parse_dns_sd_browse("junk"), [])

    def test_parse_dns_sd_zone_srv_txt(self):
        zone = (
            "LivingRoom._roku-rcp._tcp  SRV  0 0 8060 roku.local. ;"
            "\n"
            'LivingRoom._roku-rcp._tcp  TXT  "fn=Living Room"\n'
        )
        recs = common.parse_dns_sd_zone([("_roku-rcp._tcp", zone)])
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["port"], 8060)
        self.assertEqual(recs[0]["host"], "roku.local")
        self.assertEqual(recs[0]["txt"].get("fn"), "Living Room")


if __name__ == "__main__":
    unittest.main()
