"""Windows thin client for the Android Dock Menu already used by antiX."""
import ctypes as ct
from ctypes import wintypes as wt
from collections import deque
from pathlib import Path
import queue
import subprocess as sp
import threading
import time
import tkinter as tk
from tkinter import ttk
import uuid

from dock_portable import FLAGS, command, devices, display_id, read_output, run

MENU = "com.dockstation.menu/.MainActivity"
ASSETS = Path(__file__).parent / "phone"
REMOTE = "/data/local/tmp/dock-station-win"
AUTO = "Авто · по размеру окна"
WINDOW_PROFILES = (AUTO, "Планшет · 2880×2160", "Телефон · 1280×2772", "Full HD · 1920×1080")
FILES = ("handler.sh", "apps.tsv", "apps_enabled", "head.html", "tail.html", "home.html",
         "empty.html", "404.html", "Ubuntu-R.ttf", "pixel.ttf")


def video_command(serial, profile, width, height, windows_dpi):
    if profile != AUTO:
        return command(serial, profile, True, True)
    # Use the actual video surface, excluding the title and navigation bars.
    # Align to encoder blocks. SDL centers the remaining few pixels.
    width, height = width // 8 * 8, height // 8 * 8
    dpi = max(160, min(round(windows_dpi * 160 / 96), height // 3))
    return ["scrcpy", "-s", serial, "--keyboard=uhid", "--max-fps=30",
            "--video-bit-rate=32M", "--flex-display", "--render-fit=letterbox",
            f"--new-display={width}x{height}/{dpi}"]


def win_api():
    api = ct.WinDLL("user32", use_last_error=True)
    for name, result, params in [
        ("FindWindowW", wt.HWND, [wt.LPCWSTR, wt.LPCWSTR]),
        ("SetParent", wt.HWND, [wt.HWND, wt.HWND]),
        ("GetWindowLongW", wt.LONG, [wt.HWND, ct.c_int]),
        ("SetWindowLongW", wt.LONG, [wt.HWND, ct.c_int, wt.LONG]),
        ("GetWindowRect", wt.BOOL, [wt.HWND, ct.POINTER(wt.RECT)]),
        ("GetClientRect", wt.BOOL, [wt.HWND, ct.POINTER(wt.RECT)]),
        ("MoveWindow", wt.BOOL, [wt.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.BOOL]),
        ("SetFocus", wt.HWND, [wt.HWND]),
    ]:
        fn = getattr(api, name)
        fn.argtypes, fn.restype = params, result
    return api


def open_menu(serial, display, page="home"):
    return run("adb", "-s", serial, "shell", "am", "start", "--display", display,
               "--windowingMode", "1", "-n", MENU, "--es", "page", page)


def prepare(serial, display):
    adb = ("adb", "-s", serial)
    if not run(*adb, "shell", "pm", "path", "com.dockstation.menu").startswith("package:"):
        raise RuntimeError("На телефоне нужен Dock Menu из phone/dock-menu.apk")
    run(*adb, "shell", "mkdir", "-p", REMOTE)
    run(*adb, "push", *(str(ASSETS / name) for name in FILES), REMOTE + "/")
    # Keep the phone's selections. Do not touch the antiX display ID or server.
    run(*adb, "shell", rf"""cd {REMOTE} || exit 1
echo {display} >display_id
am get-current-user >user_id
if [ -s /sdcard/dock/apps_enabled ]; then cp /sdcard/dock/apps_enabled apps_enabled; fi
cmd package query-activities --components --user current -a android.intent.action.MAIN -c android.intent.category.LAUNCHER >components
if grep -q / components; then
  awk -F'/' '/^[A-Za-z0-9_.]+\// {{print $1}}' components | sort -u >packages
  if [ -s packages ]; then
    awk -F'|' 'NR==FNR{{installed[$1]=1;next}} $2 in installed {{print;delete installed[$2]}}
      END{{for(p in installed) if(p!="com.dockstation.menu") print "extra|"p"|+|"p}}' packages apps.tsv >catalog
    mv catalog apps.tsv
  fi
fi""")
    server = sp.Popen([*adb, "shell", "-tt",
                       f"cd {REMOTE} && export DOCK_ROOT={REMOTE} && exec /system/bin/nc -L -p 8765 -s 127.0.0.1 /system/bin/sh {REMOTE}/handler.sh"],
                      stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL, creationflags=FLAGS)
    try:
        time.sleep(.45)
        if server.poll() is not None:
            raise RuntimeError("Порт 8765 занят или Android не запустил сервер меню.")
        run(*adb, "shell", "am", "force-stop", "com.dockstation.menu")
        open_menu(serial, display)
        return server
    except Exception:
        terminate(server)
        raise


def terminate(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except sp.TimeoutExpired:
            proc.kill()
            proc.wait()


class Station:
    def __init__(self, root):
        self.root = root
        self.api = win_api()
        self.events = queue.Queue()
        self.player = self.server = self.hwnd = self.display = None
        self.generation = 0
        self.busy = False
        root.title("Dock Station  •  Android")
        root.geometry("1024x640")
        root.state("zoomed")
        root.minsize(780, 470)
        root.configure(bg="#10141e")
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", borderwidth=0, padding=8, background="#273347", foreground="white")
        style.map("TButton", background=[("active", "#355069")], foreground=[("disabled", "#8492a5")])
        bar = tk.Frame(root, bg="#182131", padx=9, pady=7)
        bar.pack(side="bottom", fill="x")
        self.toggle = ttk.Button(bar, text="Запустить", command=self.start)
        self.toggle.pack(side="right")
        self.controls = []
        for name, action in [("Назад", "4"), ("Домой", "home"), ("Избранное", "apps"),
                             ("Приложения", "desktop"), ("Звук −", "25"), ("Звук +", "24")]:
            btn = ttk.Button(bar, text=name, command=lambda a=action: self.send(a))
            btn.pack(side="left", padx=2)
            self.controls.append(btn)
        self.screen = tk.Frame(root, bg="black", borderwidth=0, highlightthickness=0)
        self.screen.pack(fill="both", expand=True)
        self.screen.bind("<Configure>", self.resize)
        self.setup = tk.Frame(self.screen, bg="#10141e")
        self.setup.place(relx=.5, rely=.5, anchor="center")
        tk.Label(self.setup, text="Dock Station", font=("Segoe UI", 26, "bold"),
                 bg="#10141e", fg="#71e5c2").pack(pady=10)
        self.status = tk.StringVar()
        tk.Label(self.setup, textvariable=self.status, wraplength=610, bg="#10141e",
                 fg="white", font=("Segoe UI", 11)).pack(pady=10)
        self.phone = ttk.Combobox(self.setup, state="readonly", width=31)
        self.phone.pack(pady=5)
        self.profile = ttk.Combobox(self.setup, state="readonly", width=31,
                                    values=WINDOW_PROFILES)
        self.profile.current(0)
        self.profile.pack(pady=5)
        tk.Label(self.setup, text="Авто подстраивает экран Android под окно. Для мелких кнопок выберите «Планшет».",
                 bg="#10141e", fg="#aabbd2").pack()
        self.off = tk.BooleanVar(value=False)
        tk.Checkbutton(self.setup, text="Погасить экран телефона при запуске", variable=self.off,
                       bg="#10141e", fg="white", selectcolor="#253347").pack(pady=5)
        ttk.Button(self.setup, text="Обновить устройства", command=self.scan).pack(pady=5)
        self.scan()
        self.poll()

    def scan(self):
        if self.busy or self.player:
            return
        self.status.set("Поиск телефона…")
        self.phone.set("")
        def found(result):
            ready, blocked = result
            self.phone.configure(values=ready)
            if ready:
                self.phone.current(0)
                self.status.set("Выберите телефон и нажмите «Запустить». Звук выводится на ПК.")
            else:
                self.status.set("Подключите телефон и разрешите ADB. " + ", ".join(blocked))
        self.task(lambda: devices(run("adb", "devices")), found)

    def task(self, work, done):
        self.busy = True
        epoch = self.generation
        def worker():
            try:
                value = work()
            except Exception as error:
                value = error
            self.events.put((epoch, done, value))
        threading.Thread(target=worker, daemon=True).start()

    def start(self):
        if self.busy or not self.phone.get():
            return
        self.serial = self.phone.get()
        self.title = "Dock-" + uuid.uuid4().hex
        self.root.update_idletasks()
        dpi_fn = getattr(self.api, "GetDpiForWindow", None)
        dpi = dpi_fn(wt.HWND(self.screen.winfo_id())) if dpi_fn else 96
        args = video_command(self.serial, self.profile.get(), self.screen.winfo_width(),
                             self.screen.winfo_height(), dpi)
        args += ["--window-title=" + self.title, "--window-borderless", "--window-x=-16000",
                 "--audio-source=output", "--require-audio", "--no-power-on", "--no-vd-system-decorations"]
        if self.off.get():
            args.append("--turn-screen-off")
        self.log = deque(maxlen=120)
        try:
            self.player = sp.Popen(args, stdout=sp.PIPE, stderr=sp.STDOUT, creationflags=FLAGS)
        except OSError as error:
            self.status.set(str(error))
            return
        threading.Thread(target=read_output, args=(self.player.stdout, self.log), daemon=True).start()
        self.deadline = time.monotonic() + 30
        self.toggle.configure(text="Остановить", command=self.stop)
        self.status.set("Запуск виртуального дисплея Android…")
        self.phone.configure(state="disabled")
        self.profile.configure(state="disabled")

    def resize(self, *_):
        if not self.hwnd:
            return
        # SDL can restore its preferred size on the first video frame or rotation.
        # Compare native rectangles in the same DPI context before resizing.
        host = self.screen.winfo_id()
        parent, child, area = wt.RECT(), wt.RECT(), wt.RECT()
        if not (self.api.GetWindowRect(host, ct.byref(parent)) and
                self.api.GetWindowRect(self.hwnd, ct.byref(child)) and
                self.api.GetClientRect(host, ct.byref(area))):
            return
        if area.right > 0 and area.bottom > 0 and bytes(parent) != bytes(child):
            self.api.MoveWindow(self.hwnd, 0, 0, area.right, area.bottom, True)

    def attach(self, server):
        self.server = server
        child = self.api.FindWindowW(None, self.title)
        if not child:
            raise RuntimeError("Не найдено окно scrcpy.")
        style = self.api.GetWindowLongW(child, -16)
        self.api.SetWindowLongW(child, -16, (style & ~0x80000000) | 0x40000000)
        ct.set_last_error(0)
        if not self.api.SetParent(child, self.screen.winfo_id()) and ct.get_last_error():
            raise ct.WinError(ct.get_last_error())
        self.hwnd = child
        self.setup.place_forget()
        self.resize()
        self.api.SetFocus(child)
        self.root.title(f"Dock Station  •  Android  •  Экран {self.display}  •  Звук на ПК")

    def send(self, action):
        if not self.hwnd or self.busy:
            return
        serial, display = self.serial, self.display
        def work():
            if action.isdigit():
                return run("adb", "-s", serial, "shell", "input", "-d", display, "keyevent", action)
            return open_menu(serial, display, action)
        self.task(work, lambda _: self.api.SetFocus(self.hwnd))

    def poll(self):
        try:
            if not self.events.empty():
                epoch, done, value = self.events.get()
                if epoch == self.generation:
                    self.busy = False
                    if isinstance(value, Exception):
                        raise value
                    done(value)
                elif isinstance(value, sp.Popen):
                    terminate(value)
            if self.player:
                self.resize()
                log = "".join(self.log.copy())
                if self.player.poll() is not None:
                    self.stop(log[-320:] or "Отключено")
                elif self.server and self.server.poll() is not None:
                    self.stop("Сервер Dock Menu завершился.")
                elif not self.display:
                    display = display_id(log)
                    if display and self.api.FindWindowW(None, self.title):
                        self.display = display
                        self.status.set("Запуск Dock Menu на телефоне…")
                        serial = self.serial
                        self.task(lambda: prepare(serial, display), self.attach)
                    elif time.monotonic() > self.deadline:
                        self.stop("Не удалось открыть дисплей. " + log[-220:])
        except Exception as error:
            self.stop(str(error))
        for btn in self.controls:
            btn.configure(state="normal" if self.hwnd and not self.busy else "disabled")
        self.timer = self.root.after(150, self.poll)

    def stop(self, reason="Сеанс завершён"):
        self.generation += 1
        self.busy = False
        terminate(self.server)
        terminate(self.player)
        self.player = self.server = self.hwnd = self.display = None
        self.toggle.configure(text="Запустить", command=self.start)
        self.phone.configure(state="readonly")
        self.profile.configure(state="readonly")
        self.setup.place(relx=.5, rely=.5, anchor="center")
        self.root.title("Dock Station  •  Android")
        self.status.set(reason)

    def close(self):
        self.root.after_cancel(self.timer)
        self.stop()
        self.root.destroy()


def enable_dpi():
    # Match scrcpy's monitor-aware SDL window before Tk creates any handles.
    try:
        ct.windll.user32.SetProcessDpiAwarenessContext(ct.c_void_p(-4))
    except AttributeError:
        ct.windll.user32.SetProcessDPIAware()


if __name__ == "__main__":
    enable_dpi()
    window = tk.Tk()
    Station(window)
    window.mainloop()
