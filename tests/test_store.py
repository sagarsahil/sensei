"""Persistent store behaviour."""
import os
import tempfile
import unittest

from core.store import Bus, Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "state.json")
        self.bus = Bus()
        self.store = Store(self.bus, path=self.path, max_events=5, max_history=3)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_and_reload(self):
        self.store.devices["abc"] = {"id": "abc", "name": "Test", "tags": [], "notes": ""}
        self.store.settings["theme"] = "light"
        self.store.save()
        other = Store(Bus(), path=self.path)
        self.assertIn("abc", other.devices)
        self.assertEqual(other.settings["theme"], "light")

    def test_event_trim(self):
        for i in range(10):
            self.store.event("test", f"msg {i}")
        self.assertEqual(len(self.store.data["events"]), 5)
        self.assertEqual(self.store.data["events"][0]["message"], "msg 5")

    def test_history_trim(self):
        dev = {"id": "d1", "history": []}
        for i in range(10):
            self.store.add_sample(dev, True, float(i))
        self.assertEqual(len(dev["history"]), 3)

    def test_reset_keeps_settings(self):
        self.store.settings["theme"] = "light"
        self.store.devices["x"] = {"id": "x"}
        self.store.data["tokens"] = {"x": "tok"}
        self.store.reset()
        self.assertEqual(self.store.devices, {})
        self.assertEqual(self.store.data["tokens"], {})
        self.assertEqual(self.store.settings["theme"], "light")
        self.assertTrue(os.path.isfile(self.path))

    def test_bus_publish(self):
        q = self.bus.subscribe()
        self.bus.publish("state", {"ok": True})
        kind, data = q.get(timeout=1)
        self.assertEqual(kind, "state")
        self.assertEqual(data["ok"], True)
        self.bus.unsubscribe(q)


if __name__ == "__main__":
    unittest.main()
