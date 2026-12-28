"""Portable Dock Station controller. Requires Python 3.9+, Tk, adb and scrcpy."""
from collections import deque
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import time
import tkinter as tk
import dock_ui

CONFIG = Path.home() / ".dock-station.json"
PROFILES = {
    "Eee PC · 1024×600": ("1024x600/140", 30, "5M"),
    "HD · 1280×720": ("1280x720/160", 30, "5M"),
    "Full HD · 1920×1080": ("1920x1080/240", 60, "12M"),
    "Планшет · 2880×2160": ("2880x2160/400", 30, "18M"),
    "Телефон · 1280×2772": ("1280x2772/520", 30, "12M"),
    "Зеркало телефона": (None, 30, "5M"),
}
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(*args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            timeout=30, creationflags=FLAGS)
    output = result.stdout.decode("utf-8", "replace").strip()
    if result.returncode or re.search(r"^Error[ :]", output, re.M):
        raise RuntimeError(output[-300:] or f"{args[0]} завершился с кодом {result.returncode}")
    return output


def devices(output):
    ready, blocked = [], []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            if parts[1] == "device":
                ready.append(parts[0])
            elif parts[1] in ("offline", "unauthorized"):
                blocked.append(" ".join(parts[:2]))
    return ready, blocked


def applications(output):
    rows = re.findall(r"^[ \t]*[*-][ \t]+(.+?)[ \t]+([A-Za-z0-9_.]+)[ \t]*\r?$",
                      output, re.M)
    if not rows:
        raise RuntimeError("Список приложений пуст. Проверьте scrcpy --list-apps.")
    return sorted(rows, key=lambda row: row[0].casefold())


def display_id(log):
    match = re.search(r"New display:[^\r\n]*\bid=([1-9]\d*)\b", log, re.I)
    return match.group(1) if match else None


def command(serial, profile, audio, uhid):
    size, fps, bitrate = PROFILES[profile]
    args = ["scrcpy", "-s", serial, f"--max-fps={fps}", f"--video-bit-rate={bitrate}"]
    if size:
        args.append("--new-display=" + size)
    if not audio:
        args.append("--no-audio")
    if uhid:
        args.append("--keyboard=uhid")
    return args


def read_output(stream, lines):
    with stream:
        for line in stream:
            lines.append(line.decode("utf-8", "replace"))


def read_config():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


class Dock:
    def __init__(self, root):
        self.root = root
        root.title("Dock Station")
        root.minsize(460, 410)
        root.geometry("530x540")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.events = queue.Queue()
        self.process = self.log = self.target = None
        self.apps = []
        self.busy = False
        config = read_config()
        favorites = config.get("favorites")
        self.favorites = {p for p in favorites if isinstance(p, str)} if isinstance(favorites, list) else set()
        self.pending = None
        dock_ui.build(self, config, list(PROFILES))
        self.scan()
        self.poll()

    def save(self):
        data = dict(profile=self.profile.get(), audio=self.audio.get(),
                    uhid=self.uhid.get(), favorites=sorted(self.favorites))
        try:
            CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as error:
            self.status.set(str(error))

    def update_controls(self):
        active = self.process is not None
        locked = active or self.busy
        for box in (self.phone, self.profile):
            box.configure(state="disabled" if locked else "readonly")
        for button in self.settings:
            button.configure(state="disabled" if locked else "normal")
        self.toggle.configure(text="Остановить" if active else "Запустить",
                              command=self.stop if active else self.start,
                              state="normal" if active or (self.phone.get() and not self.busy) else "disabled")
        for button in self.nav.winfo_children():
            button.configure(state="normal" if self.target and not self.busy else "disabled")

    def task(self, message, work, done):
        self.busy = True
        self.status.set(message)
        self.update_controls()

        def worker():
            try:
                self.events.put((done, work()))
            except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                self.events.put((self.status.set, str(error)))

        threading.Thread(target=worker, daemon=True).start()

    def scan(self):
        old = self.phone.get()
        self.phone.set("")
        self.phone.configure(values=())
        self.apps = []
        self.filter()

        def found(result):
            ready, blocked = result
            self.phone.configure(values=ready)
            if ready:
                self.phone.set(old if old in ready else ready[0])
                self.load_apps()
            else:
                self.status.set("Проверьте USB и разрешение отладки ADB. " + ", ".join(blocked))

        self.task("Поиск устройств…", lambda: devices(run("adb", "devices")), found)

    def load_apps(self):
        serial = self.phone.get()
        self.apps = []
        self.filter()

        def loaded(rows):
            self.apps = rows
            self.filter()
            self.status.set("Нажмите на плитку для запуска. Поиск по названию или пакету.")

        self.task("Чтение приложений…", lambda: applications(run("scrcpy", "-s", serial, "--list-apps")), loaded)

    def filter(self, *_):
        query = self.search.get().strip().casefold()
        self.visible = sorted(((name, pkg) for name, pkg in self.apps
                               if query in (name + " " + pkg).casefold()),
                              key=lambda row: row[1] not in self.favorites)
        if self.only_favorites.get():
            self.visible = [row for row in self.visible if row[1] in self.favorites]
        self.canvas.yview_moveto(0)
        dock_ui.draw(self)

    def favorite(self, pkg):
        self.favorites.symmetric_difference_update([pkg])
        self.filter()
        self.save()

    def start(self):
        self.save()
        args = command(self.phone.get(), self.profile.get(), self.audio.get(), self.uhid.get())
        try:
            self.log = deque(maxlen=100)
            self.process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                            creationflags=FLAGS)
            threading.Thread(target=read_output, args=(self.process.stdout, self.log),
                             daemon=True).start()
        except OSError as error:
            self.stop(str(error))
            return
        self.deadline = time.monotonic() + 25
        self.status.set("Запуск scrcpy…")
        self.update_controls()

    def control(self, *args):
        if not self.target or self.busy:
            return
        serial = self.phone.get()
        self.task("Выполнение…", lambda: run("adb", "-s", serial, "shell", *args),
                  lambda _: self.status.set("Готово"))

    def launch(self, *_):
        if self.visible:
            self.open_package(self.visible[0][1])

    def open_package(self, pkg):
        if self.busy:
            return
        if not self.target:
            self.pending = pkg
            if not self.process:
                self.start()
            return
        self.control("am", "start", "--display", self.target, "-a", "android.intent.action.MAIN",
                     "-c", "android.intent.category.LAUNCHER", "-p", pkg)

    def poll(self):
        try:
            done, result = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            self.busy = False
            done(result)
            self.update_controls()
        if self.process:
            code = self.process.poll()
            if code is not None or not self.target:
                output = "".join(self.log.copy()).strip()
                if code is not None:
                    self.stop(output[-260:] if code else "Сеанс завершён")
                else:
                    if PROFILES[self.profile.get()][0]:
                        self.target = display_id(output)
                    elif "Texture" in output:
                        self.target = "0"
                    if self.target:
                        self.status.set("Экран " + self.target + " готов. Выберите приложение.")
                        self.update_controls()
                        if self.pending:
                            package, self.pending = self.pending, None
                            self.open_package(package)
                    elif time.monotonic() > self.deadline:
                        self.stop("Экран недоступен. Попробуйте зеркало. " + output[-170:])
        self.root.after(200, self.poll)

    def stop(self, message="Сеанс остановлен"):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.process = self.log = self.target = None
        self.pending = None
        self.status.set(message)
        self.update_controls()

    def close(self):
        self.stop()
        self.save()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    Dock(window)
    window.mainloop()
