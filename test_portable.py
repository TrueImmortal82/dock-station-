import unittest
import dock_portable as dock


class PortableTests(unittest.TestCase):
    def test_devices(self):
        output = "List of devices attached\na\tdevice\nb offline\nc unauthorized\nhost:5555 device\n"
        self.assertEqual(dock.devices(output), (["a", "host:5555"], ["b offline", "c unauthorized"]))

    def test_apps(self):
        output = "INFO: Apps\r\n * Часы   com.clock\r\n - A B   com.example.a_b\r\n - Bad   pkg&echo"
        self.assertEqual(dock.applications(output), [("A B", "com.example.a_b"), ("Часы", "com.clock")])
        with self.assertRaises(RuntimeError):
            dock.applications("ERROR: device disconnected")

    def test_virtual_only(self):
        self.assertIsNone(dock.display_id("pid=42\nNew display: (id=0)"))
        self.assertEqual(dock.display_id("pid=42\n[server] INFO: New display: 1280x720/160 (id=73)"), "73")

    def test_profiles(self):
        for profile, (size, fps, bitrate) in dock.PROFILES.items():
            args = dock.command("abc", profile, False, True)
            self.assertEqual(args[:3], ["scrcpy", "-s", "abc"])
            self.assertIn("--no-audio", args)
            self.assertIn("--keyboard=uhid", args)
            self.assertEqual([a for a in args if a.startswith("--new-display")],
                             ["--new-display=" + size] if size else [])
