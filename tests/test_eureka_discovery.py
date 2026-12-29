import unittest

from eureka_discovery import ServiceRegistry


class TestServiceRegistry(unittest.TestCase):
    def test_register_discover_round_robin(self) -> None:
        now = 1000.0
        reg = ServiceRegistry(clock=lambda: now)
        a = reg.register("api", "10.0.0.1", 8080, instance_id="a", tags=["v1"])
        b = reg.register("api", "10.0.0.2", 8080, instance_id="b", tags=["v2"])
        self.assertEqual(a.address, "10.0.0.1:8080")

        self.assertEqual(len(reg.discover("api")), 2)
        self.assertEqual([i.instance_id for i in reg.discover("api", tag="v1")], ["a"])

        picks = [reg.resolve("api").instance_id, reg.resolve("api").instance_id, reg.resolve("api").instance_id]
        self.assertEqual(picks, ["a", "b", "a"])
        self.assertTrue(reg.deregister("api", b.instance_id))
        self.assertEqual(len(reg.discover("api")), 1)

    def test_ttl_expiry_and_heartbeat(self) -> None:
        clock = {"t": 100.0}
        reg = ServiceRegistry(clock=lambda: clock["t"])
        inst = reg.register("worker", "127.0.0.1", 9000, instance_id="w1", ttl_seconds=10.0)

        clock["t"] = 108.0
        self.assertTrue(reg.heartbeat("worker", inst.instance_id))
        clock["t"] = 115.0
        self.assertEqual(len(reg.discover("worker")), 1)

        clock["t"] = 125.0
        self.assertEqual(reg.discover("worker"), [])
        self.assertIsNone(reg.resolve("worker"))


if __name__ == "__main__":
    unittest.main()
