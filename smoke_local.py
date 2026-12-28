"""Optional integration check: python smoke_local.py SERIAL [LAUNCHER_PACKAGE]."""
import sys
import tempfile
import time
from pathlib import Path

import dock_portable as dock


def check(serial, package=None):
    with tempfile.TemporaryDirectory() as folder:
        dock.CONFIG = Path(folder) / "test.json"
        root = dock.tk.Tk()
        root.withdraw()
        panel = dock.Dock(root)

        def wait(condition):
            end = time.monotonic() + 35
            while not condition() and time.monotonic() < end:
                root.update()
                time.sleep(0.05)
            if not condition():
                raise RuntimeError(panel.status.get())

        try:
            wait(lambda: not panel.busy)
            if serial not in panel.phone["values"]:
                raise RuntimeError("Requested device unavailable")
            if panel.phone.get() != serial:
                panel.phone.set(serial)
                panel.load_apps()
                wait(lambda: not panel.busy)
            if not panel.apps:
                raise RuntimeError(panel.status.get())
            print("Apps:", len(panel.apps))
            panel.start()
            wait(lambda: panel.target or not panel.process)
            if not panel.target:
                raise RuntimeError(panel.status.get())
            print("Virtual display:", panel.target)
            if package:
                panel.search.set(package)
                if not panel.visible or panel.visible[0][1] != package:
                    raise RuntimeError("Package unavailable or ambiguous")
                panel.launch()
                wait(lambda: not panel.busy)
                if panel.status.get() != "Готово":
                    raise RuntimeError(panel.status.get())
                print("Launch accepted")
        finally:
            panel.close()


if __name__ == "__main__":
    check(*sys.argv[1:])
