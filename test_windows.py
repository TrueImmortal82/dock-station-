import unittest
from unittest.mock import patch, MagicMock

import dock_windows as dock


class WindowsTests(unittest.TestCase):
    def test_windows_display_profiles(self):
        sizes = [next(arg.split("=")[1] for arg in dock.command("phone", profile, True, True)
                      if arg.startswith("--new-display=")) for profile in dock.WINDOW_PROFILES[1:]]
        self.assertEqual(sizes[0], "2880x2160/400")
        self.assertIn("1280x2772/520", sizes)

    def test_auto_fits_video_area(self):
        args = dock.video_command("phone", dock.WINDOW_PROFILES[0], 1920, 1059, 120)
        self.assertIn("--flex-display", args)
        self.assertIn("--render-fit=letterbox", args)
        self.assertIn("--new-display=1920x1056/200", args)
        small = dock.video_command("phone", dock.AUTO, 1001, 598, 144)
        self.assertIn("--new-display=1000x592/197", small)
        fixed = dock.video_command("phone", dock.WINDOW_PROFILES[1], 1920, 1059, 120)
        self.assertNotIn("--flex-display", fixed)

    def test_assets_exist(self):
        for name in dock.FILES:
            self.assertTrue((dock.ASSETS / name).is_file(), name)

    @patch("dock_windows.run")
    def test_android_menu_on_selected_display(self, run):
        dock.open_menu("phone-a", "82", "home")
        run.assert_called_once_with("adb", "-s", "phone-a", "shell", "am", "start",
                                    "--display", "82", "--windowingMode", "1",
                                    "-n", "com.dockstation.menu/.MainActivity", "--es", "page", "home")

    @patch("dock_windows.run", return_value="")
    def test_no_silent_install(self, run):
        with self.assertRaisesRegex(RuntimeError, "Dock Menu"):
            dock.prepare("phone-a", "81")
        self.assertEqual(run.call_count, 1)

    @patch("dock_windows.time.sleep")
    @patch("dock_windows.sp.Popen")
    @patch("dock_windows.run", return_value="package:menu")
    def test_session_is_scoped(self, run, popen, sleep):
        process = MagicMock()
        process.poll.return_value = None
        popen.return_value = process
        self.assertIs(dock.prepare("phone-a", "83"), process)
        self.assertIn("echo 83 >display_id", run.call_args_list[3].args[-1])
        self.assertIn("127.0.0.1", popen.call_args.args[0][-1])
        self.assertIn("83", run.call_args.args)
        self.assertEqual(run.call_args.args[-3:], ("--es", "page", "home"))
