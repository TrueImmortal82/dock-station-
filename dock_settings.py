#!/usr/bin/env python3
"""Slide-out quick settings for the dock: brightness, volume, battery, Wi-Fi."""

import atexit
import os
import re
import subprocess
import sys
from pathlib import Path
import tkinter as tk

import dock_appicons
import dock_icons
import dock_text

HERE = Path(__file__).resolve().parent
LOCK = HERE / ".settings_lock"
CMD = HERE / ".settings_cmd"

if LOCK.exists():
    try:
        old_pid = int(LOCK.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        old_pid = 0
    if old_pid and Path("/proc/%d" % old_pid).exists():
        raise SystemExit(0)
LOCK.write_text(str(os.getpid()), encoding="ascii")
atexit.register(lambda: LOCK.unlink(missing_ok=True))

BACKLIGHT = Path("/sys/class/backlight/intel_backlight")
MAX_BACKLIGHT = int((BACKLIGHT / "max_brightness").read_text())
BATTERY = Path("/sys/class/power_supply/BAT0")
WIFI_STATE = Path("/sys/class/net/wlan0/operstate")
APPS_CATALOG = HERE / "phone" / "apps.tsv"
APPS_LOCAL = HERE / "apps_selected"
APPS_TMP = HERE / ".apps_enabled.tmp"
APPS_REMOTE = "/sdcard/dock/apps_enabled"

W, H = 340, 554
FINAL_X = 1024 - W
BG = "#0d121b"
HEADER = "#141c29"
LINE = "#263245"
TRACK = "#202a38"
ACCENT = "#5da4ff"
TEXT = "#e6edf8"
MUTED = "#90a0b6"
BTN = "#1b2534"
BTN_HOVER = "#2a3a55"

RESIDENT = "--resident" in sys.argv
page = "main"
hover = None
visible = False
wifi_confirm = False
battery_text = "?"
regions = []
anim_id = None
apps_catalog = []
apps_enabled = set()
apps_scroll = 0
brightness_value = 0
volume_value = 0


def run(command, stdin=None):
    return subprocess.run(command, input=stdin, text=True,
                          capture_output=True, check=False)


def get_brightness():
    return int((BACKLIGHT / "brightness").read_text()) * 100 // MAX_BACKLIGHT


def set_brightness(value):
    value = max(1, min(100, int(value)))
    target = max(1, min(MAX_BACKLIGHT, MAX_BACKLIGHT * value // 100))
    # Пользователь уже в группе video — sudo с паролем тут не нужен.
    (BACKLIGHT / "brightness").write_text(str(target))


def get_volume():
    match = re.search(r"\[(\d+)%\]", run(["amixer", "sget", "Master"]).stdout)
    return int(match.group(1)) if match else 0


def set_volume(value):
    value = max(0, min(100, int(value)))
    run(["amixer", "sset", "Master", "%s%%" % value])


def wifi_is_up():
    try:
        return WIFI_STATE.read_text().strip() == "up"
    except OSError:
        return False


def load_catalog():
    try:
        for line in APPS_CATALOG.read_text(encoding="utf-8").splitlines():
            parts = line.split("|")
            if len(parts) == 4:
                apps_catalog.append(tuple(parts))
    except OSError:
        pass


def load_enabled_local():
    """Быстрый старт: счётчик плиток без обращения к телефону."""
    global apps_enabled
    if APPS_LOCAL.exists():
        apps_enabled = {line.strip() for line in
                        APPS_LOCAL.read_text(encoding="utf-8").splitlines()
                        if line.strip()}


def load_enabled():
    global apps_enabled
    remote = run(["adb", "shell", "cat", APPS_REMOTE]).stdout
    if remote.strip():
        source = remote
    elif APPS_LOCAL.exists():
        source = APPS_LOCAL.read_text(encoding="utf-8")
    else:
        source = ""
    apps_enabled = {line.strip() for line in source.splitlines() if line.strip()}


def save_enabled():
    payload = "\n".join(sorted(apps_enabled)) + "\n"
    APPS_LOCAL.write_text(payload, encoding="utf-8")
    APPS_TMP.write_text(payload, encoding="utf-8")
    run(["adb", "push", str(APPS_TMP), APPS_REMOTE])
    APPS_TMP.unlink(missing_ok=True)


def reload_menu():
    """Оболочка на телефоне сама перезагружает текущую страницу по broadcast."""
    run(["adb", "shell", "am", "broadcast",
         "-a", "com.dockstation.menu.RELOAD"])


def read_levels():
    global brightness_value, volume_value
    brightness_value = get_brightness()
    volume_value = get_volume()


def read_battery():
    global battery_text
    try:
        capacity = BATTERY.joinpath("capacity").read_text().strip()
        status = BATTERY.joinpath("status").read_text().strip()
        battery_text = "%s%% · %s" % (capacity, status)
    except OSError:
        battery_text = "?"


def show_settings():
    """Окно уже создано и спрятано: появление занимает один кадр, не 2,5 с."""
    global visible
    if visible:
        return
    read_levels()
    read_battery()
    place(FINAL_X)
    root.deiconify()
    root.lift()
    root.update_idletasks()
    visible = True
    render()


def hide_settings():
    if not visible:
        return
    stop_animation()
    slide_out()


root = tk.Tk()
root.overrideredirect(True)
root.attributes("-topmost", True)
root.configure(bg=BG)
canvas = tk.Canvas(root, width=W, height=H, bg=BG,
                   highlightthickness=0, bd=0)
canvas.pack(fill="both", expand=True)


def place(x):
    root.geometry("%dx%d+%d+0" % (W, H, int(x)))


def rounded(x0, y0, x1, y1, r, **kw):
    # Без smooth=True: сплайн Tk «размазывает» углы, особенно на длинных
    # строках списка приложений. Достаточно часто ломаная выглядит чётко.
    import math
    points = []
    for cx, cy, start in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                          (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for angle in range(start, start + 91, 5):
            rad = math.radians(angle)
            points.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
    return canvas.create_polygon(points, **kw)


def label(x, y, value, size=13, color=TEXT, anchor="w", bold=False):
    # PIL/FreeType rasterizes at whole pixels, so small text stays crisp on 1024x600.
    return dock_text.draw(canvas, x, y, value, size, color, anchor, bold)


def region(name, x0, y0, x1, y1):
    regions.append((name, x0, y0, x1, y1))


def draw_level(x0, y0, x1, y1, value):
    rounded(x0, y0, x1, y1, 6, fill=TRACK, outline="")
    width = x1 - x0 - 4
    filled = x0 + 2 + max(2, int(width * min(100, max(0, value)) / 100))
    rounded(x0 + 2, y0 + 2, filled, y1 - 2, 4, fill=ACCENT, outline="")


def draw_round(cx, cy, r, name, plus=False):
    active = hover == name
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                       fill=BTN_HOVER if active else BTN, outline=LINE, width=2)
    color = TEXT if active else MUTED
    canvas.create_line(cx - 7, cy, cx + 7, cy, fill=color, width=3,
                       capstyle="round")
    if plus:
        canvas.create_line(cx, cy - 7, cx, cy + 7, fill=color, width=3,
                           capstyle="round")
    region(name, cx - r, cy - r, cx + r, cy + r)


def draw_header(title, back=False):
    canvas.create_rectangle(0, 0, W, 64, fill=HEADER, outline="")
    canvas.create_line(0, 63, W, 63, fill=LINE)
    if back:
        canvas.create_image(32, 32, image=dock_icons.photo("back", TEXT))
        region("back", 17, 17, 47, 47)
    label(70 if back else 24, 33, title, 17, TEXT, bold=True)

    active = hover == "close"
    canvas.create_oval(W - 44, 18, W - 16, 46,
                       fill=BTN_HOVER if active else BTN, outline=LINE, width=2)
    canvas.create_image(W - 30, 32, image=dock_icons.photo("close", TEXT, 18))
    region("close", W - 44, 18, W - 16, 46)


def draw_wifi_icon(cx, cy):
    canvas.create_image(cx, cy, image=dock_icons.photo("wifi", TEXT))


def draw_battery_icon(x, y):
    canvas.create_rectangle(x, y, x + 26, y + 12, outline=MUTED, width=1.5)
    canvas.create_rectangle(x + 27, y + 4, x + 29, y + 8, fill=MUTED)


def draw_tiles_icon(cx, cy):
    canvas.create_image(cx, cy, image=dock_icons.photo("grid", MUTED, 18))


def render_main():
    global brightness_value, volume_value
    draw_header("Настройки")
    label(24, 94, "Яркость", 13, MUTED)
    label(W - 24, 94, "%d%%" % brightness_value, 13, ACCENT, anchor="e")
    draw_level(24, 108, W - 24, 124, brightness_value)
    draw_round(132, 160, 22, "bright_down")
    draw_round(208, 160, 22, "bright_up", plus=True)

    label(24, 216, "Громкость", 13, MUTED)
    label(W - 24, 216, "%d%%" % volume_value, 13, ACCENT, anchor="e")
    draw_level(24, 230, W - 24, 246, volume_value)
    draw_round(132, 282, 22, "vol_down")
    draw_round(208, 282, 22, "vol_up", plus=True)

    label(24, 340, "Батарея нетбука", 13, MUTED)
    draw_battery_icon(26, 356)
    label(58, 363, battery_text, 14, TEXT)

    canvas.create_line(24, 398, W - 24, 398, fill=LINE)
    active = hover == "wifi"
    rounded(24, 414, W - 24, 464, 12,
            fill=BTN_HOVER if active else BTN, outline="")
    draw_wifi_icon(50, 439)
    label(80, 431, "Wi-Fi", 14, TEXT)
    label(80, 452, "вкл" if wifi_is_up() else "выкл", 12, MUTED)
    canvas.create_image(W - 48, 439, image=dock_icons.photo("chevron", TEXT, 18))
    region("wifi", 24, 414, W - 24, 464)

    active = hover == "apps_page"
    rounded(24, 474, W - 24, 524, 12,
            fill=BTN_HOVER if active else BTN, outline="")
    draw_tiles_icon(50, 499)
    label(80, 491, "Приложения", 14, TEXT)
    label(80, 512, "%d в меню" % len(apps_enabled), 12, MUTED)
    canvas.create_image(W - 48, 494, image=dock_icons.photo("chevron", TEXT, 18))
    region("apps_page", 24, 474, W - 24, 524)


def render_wifi():
    draw_header("Wi-Fi", back=True)
    up = wifi_is_up()
    label(W / 2, 100, "Состояние", 13, MUTED, anchor="center")
    label(W / 2, 132, "включён" if up else "выключен", 20, ACCENT,
          anchor="center")

    active = hover == "wifi_toggle"
    cx, cy, r = W / 2, 228, 42
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                       fill=BTN_HOVER if active else BTN, outline=LINE, width=3)
    canvas.create_image(cx, cy, image=dock_icons.photo("power", TEXT, 60))
    region("wifi_toggle", cx - r, cy - r, cx + r, cy + r)

    if wifi_confirm:
        rounded(30, 320, W - 30, 430, 14, fill=HEADER, outline=LINE)
        label(W / 2, 348, "Выключить Wi-Fi?", 14, TEXT, anchor="center")
        label(W / 2, 372, "SSH-соединение может прерваться", 11, MUTED,
              anchor="center")
        for name, text, x in (("confirm_no", "Нет", 110),
                              ("confirm_yes", "Да", 230)):
            on = hover == name
            rounded(x - 42, 390, x + 42, 420, 14,
                    fill=BTN_HOVER if on else BTN, outline=LINE)
            label(x, 405, text, 13, TEXT, anchor="center")
            region(name, x - 42, 390, x + 42, 420)
    else:
        label(W / 2, 330,
              "Нажмите, чтобы " + ("выключить" if up else "включить"),
              12, MUTED, anchor="center")
        # PIL-рендер не центрирует многострочный текст как Tk: две строки отдельно.
        label(W / 2, 500, "Изменение состояния Wi-Fi", 11, MUTED, anchor="center")
        label(W / 2, 520, "может разорвать SSH-соединение", 11, MUTED, anchor="center")


def render_apps():
    global apps_scroll
    draw_header("Приложения", back=True)
    label(24, 82, "Плитки в меню дока", 15, TEXT, bold=True)
    label(W - 24, 82, "%d/%d" % (len(apps_enabled), len(apps_catalog)),
          13, ACCENT, anchor="e")

    top, row_height, visible = 96, 50, 404
    max_scroll = max(0, len(apps_catalog) * row_height - visible)
    apps_scroll = max(0, min(apps_scroll, max_scroll))

    for index, (app_id, pkg, _icon, name) in enumerate(apps_catalog):
        y = top + index * row_height - apps_scroll
        if y + row_height < top or y > top + visible:
            continue
        active = hover == "app:" + app_id
        checked = app_id in apps_enabled
        rounded(16, y, W - 16, y + row_height - 6, 10,
                fill=BTN_HOVER if active else BTN, outline="")

        cx, cy = 38, int(y + (row_height - 6) / 2)
        # Настоящие векторные иконки приложений вместо букв-заглушек.
        canvas.create_image(cx, cy,
                            image=dock_appicons.app_icon(
                                app_id, ACCENT if checked else LINE))
        label(62, y + 10, name, 15, TEXT, bold=True)
        label(62, y + 30, pkg, 12, "#b9c9dd")

        # Галочка рисуется в PIL на целых пикселях, без мыла Tk-канваса.
        canvas.create_image(W - 32, cy,
                            image=dock_appicons.checkbox(checked))
        region("app:" + app_id, 16, y, W - 16, y + row_height - 6)

    if max_scroll:
        track_x = W - 9
        canvas.create_line(track_x, top, track_x, top + visible,
                           fill=TRACK, width=3)
        thumb = max(24, visible * visible // (len(apps_catalog) * row_height))
        thumb_y = top + (visible - thumb) * apps_scroll // max_scroll
        canvas.create_line(track_x, thumb_y, track_x, thumb_y + thumb,
                           fill=ACCENT, width=3)



def render():
    global regions
    regions = []
    root.title("dock-settings:" + page)
    canvas.delete("all")
    if page == "main":
        render_main()
    elif page == "wifi":
        render_wifi()
    else:
        render_apps()


def find_region(x, y):
    for name, x0, y0, x1, y1 in reversed(regions):
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    return None


def stop_animation():
    global anim_id
    if anim_id is not None:
        root.after_cancel(anim_id)
        anim_id = None


def slide_out(step=0):
    global anim_id, visible
    steps = 12
    t = min(1.0, step / steps)
    place(FINAL_X + (1024 - FINAL_X) * (t * t))
    if step < steps:
        anim_id = root.after(16, lambda: slide_out(step + 1))
    else:
        anim_id = None
        # Не уничтожаем процесс: следующее нажатие шестерёнки откроет окно
        # мгновенно, без повторного импорта PIL и первого render().
        root.withdraw()
        visible = False


def toggle_wifi():
    state = "down" if wifi_is_up() else "up"
    run(["sudo", "ip", "link", "set", "wlan0", state])


def on_click(event):
    global page, wifi_confirm, apps_scroll
    global brightness_value, volume_value
    target = find_region(event.x, event.y)
    if target is None:
        return
    if target == "close":
        hide_settings()
    elif target == "back":
        previous = page
        wifi_confirm = False
        page = "main"
        render()
        if previous == "apps":
            reload_menu()
    elif target == "wifi":
        page = "wifi"
        render()
    elif target == "apps_page":
        # Чтение с телефона отложено до открытия страницы: сайдбар появляется сразу.
        load_enabled()
        apps_scroll = 0
        page = "apps"
        render()
    elif target == "bright_down":
        set_brightness(brightness_value - 10)
        brightness_value = get_brightness()
        render()
    elif target == "bright_up":
        set_brightness(brightness_value + 10)
        brightness_value = get_brightness()
        render()
    elif target == "vol_down":
        set_volume(volume_value - 5)
        volume_value = get_volume()
        render()
    elif target == "vol_up":
        set_volume(volume_value + 5)
        volume_value = get_volume()
        render()
    elif target == "wifi_toggle":
        wifi_confirm = True
        render()
    elif target == "confirm_no":
        wifi_confirm = False
        render()
    elif target == "confirm_yes":
        wifi_confirm = False
        toggle_wifi()
        render()
    elif target.startswith("app:"):
        app_id = target[4:]
        if app_id in apps_enabled:
            apps_enabled.discard(app_id)
        else:
            apps_enabled.add(app_id)
        save_enabled()
        reload_menu()
        render()


def on_scroll(event):
    global apps_scroll
    if page != "apps":
        return
    direction = getattr(event, "num", 0)
    delta = getattr(event, "delta", 0)
    if direction == 4 or delta > 0:
        apps_scroll -= 48
    elif direction == 5 or delta < 0:
        apps_scroll += 48
    else:
        return
    render()


def on_motion(event):
    global hover
    target = find_region(event.x, event.y)
    canvas.configure(cursor="hand2" if target else "")
    if target != hover:
        hover = target
        render()


def on_leave(_event):
    global hover
    hover = None
    canvas.configure(cursor="")
    render()


def refresh_battery():
    read_battery()
    if visible:
        render()
    root.after(3000, refresh_battery)


def poll_command():
    try:
        command = CMD.read_text(encoding="ascii").strip()
        CMD.unlink(missing_ok=True)
    except OSError:
        command = ""
    if command == "open":
        show_settings()
    elif command == "close":
        hide_settings()
    elif command == "quit":
        stop_animation()
        root.destroy()
        return
    root.after(200, poll_command)


canvas.bind("<Motion>", on_motion)
canvas.bind("<Leave>", on_leave)
canvas.bind("<ButtonPress-1>", on_click)
canvas.bind("<MouseWheel>", on_scroll)
canvas.bind("<Button-4>", on_scroll)
canvas.bind("<Button-5>", on_scroll)
root.bind("<Escape>", lambda _event: hide_settings())

load_catalog()
load_enabled_local()
read_levels()
read_battery()
if RESIDENT:
    # Панель живёт в фоне и ждёт команду из dock_bar.py — при клике на
    # шестерёнку она появляется за один кадр, без импорта PIL и render().
    root.withdraw()
else:
    show_settings()
refresh_battery()
poll_command()
root.mainloop()
