#!/usr/bin/env python3
"""Small local server behind the Android dock page.

Serves a grid of apps to Chrome running on the phone's virtual display.
Button presses from the Linux control bar arrive here and become adb calls.
"""

import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
DISPLAY_FILE = HERE / ".display_id"
PORT = 8765
DOCK_URL = "http://localhost:8765/"
USER_ID = os.environ.get("DOCK_USER", "0")

APPS = [
    ("🌐", "Chrome", "com.android.chrome"),
    ("📄", "Office", "com.mobisystems.office"),
    ("⚙", "Settings", "com.android.settings"),
    ("⌂", "Desktop", "org.fossify.home"),
]

PAGE = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
* { box-sizing: border-box; }
body { margin:0; background:#10131a; color:#e8edf5; font:16px system-ui,sans-serif; }
header { padding:16px 24px; font-size:22px; font-weight:600; border-bottom:1px solid #232a38; }
.hint { padding:8px 24px 0; color:#8b97ab; font-size:13px; }
.grid { display:grid; grid-template-columns:repeat(4,1fr); gap:18px; padding:24px; }
.app { background:#1a202c; border:1px solid #2b3446; border-radius:14px;
       padding:22px 12px; text-align:center; cursor:pointer; }
.app:hover { background:#253049; }
.ico { font-size:38px; }
.name { margin-top:10px; font-size:14px; }
</style></head><body>
<header>Dock Station</header>
<div class="hint">Панель кнопок — внизу экрана нетбука</div>
<div class="grid">__APPS__</div>
<script>
document.querySelectorAll('.app').forEach(function (el) {
  el.addEventListener('click', function () {
    fetch('/launch/' + el.dataset.pkg);
  });
});
</script>
</body></html>"""


def vd():
    try:
        return DISPLAY_FILE.read_text(encoding="ascii").strip()
    except OSError:
        return ""


def adb(*args):
    subprocess.run(["adb", *args], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=False)


def launch(package):
    probe = subprocess.run(
        ["adb", "shell", "cmd", "package", "resolve-activity", "--brief",
         "--user", USER_ID, package],
        capture_output=True, text=True, check=False,
    )
    lines = [line.strip() for line in probe.stdout.splitlines() if line.strip()]
    component = lines[-1] if lines else package
    adb("shell", "am", "start", "-n", component,
        "--user", USER_ID, "--display", vd())


def home():
    adb("shell", "am", "start", "-a", "android.intent.action.VIEW",
        "-d", DOCK_URL, "-p", "com.android.chrome",
        "--user", USER_ID, "--display", vd())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reply(self, body=b"", status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        path = unquote(self.path)
        if path == "/":
            cards = "".join(
                '<div class="app" data-pkg="%s"><div class="ico">%s</div>'
                '<div class="name">%s</div></div>' % (pkg, icon, name)
                for icon, name, pkg in APPS
            )
            self.reply(PAGE.replace("__APPS__", cards).encode("utf-8"))
        elif path.startswith("/launch/"):
            launch(path[len("/launch/"):])
            self.reply()
        elif path == "/home":
            home()
            self.reply()
        elif path.startswith("/key/"):
            adb("shell", "input", "keyevent", path[len("/key/"):])
            self.reply()
        elif path == "/exit":
            # Не дать dock-loop перезапустить док, пока кабель ещё вставлен.
            (HERE / ".dock_stop").write_text("stopped", encoding="ascii")
            subprocess.run(["pkill", "-x", "scrcpy"], check=False)
            self.reply()
        else:
            self.reply(status=404)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
