#!/usr/bin/env python3
"""Always-on-top icon dock bar drawn by antiX on top of the scrcpy window."""

import calendar
import math
import subprocess
import tkinter as tk
from datetime import datetime, timedelta
from pathlib import Path

import dock_icons

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT, SCREEN_HEIGHT = 1024, 46, 600
# Отдельная оболочка меню внутри Android, без Chrome и вкладок.
APP_COMPONENT = "com.dockstation.menu/.MainActivity"

BG = "#0c1017"
EDGE = "#242f40"
BTN_BG = "#151c27"
BTN_HOVER = "#223049"
BTN_ACTIVE = "#2e3d59"
ICON = "#c7d4e6"
ICON_HOVER = "#ffffff"
MUTED = "#8b97ab"
TEXT = "#e8edf5"
CARD = "#121a26"
ACCENT = "#55d68a"
TODAY_BG = "#1e3b35"
OUTER = "#000000"

MODE_FILE = HERE / ".clock_mode"
LANG_FILE = HERE / ".clock_lang"
CLOCK_MODES = ("time", "date", "week", "month")
SUBTYPE_RU = "-1807566855"
SUBTYPE_EN = "-1097284911"

MONTHS = {
    "ru": ("января", "февраля", "марта", "апреля", "мая", "июня",
           "июля", "августа", "сентября", "октября", "ноября", "декабря"),
    "en": ("January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"),
}
MONTHS_SHORT = {
    "ru": ("янв", "фев", "мар", "апр", "май", "июн",
           "июл", "авг", "сен", "окт", "ноя", "дек"),
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
}
WEEKDAYS = {
    "ru": ("Понедельник", "Вторник", "Среда", "Четверг", "Пятница",
           "Суббота", "Воскресенье"),
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
           "Saturday", "Sunday"),
}
SHORT_DAYS = {
    "ru": ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"),
    "en": ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"),
}

BW, BH, GAP = 76, 40, 14

BUTTONS = [
    ("back", "key/4"),
    ("home", "home"),
    ("apps", "apps"),
    ("desktop", "desktop"),
    ("exit", "exit"),
]
ACTION = dict(BUTTONS)
ACTION["settings"] = "settings"


def read_id(name, default=""):
    try:
        return (HERE / name).read_text(encoding="ascii").strip()
    except OSError:
        return default


def read_choice(path, default, allowed):
    try:
        value = path.read_text(encoding="ascii").strip()
    except OSError:
        return default
    return value if value in allowed else default


def save_choice(path, value):
    try:
        path.write_text(value, encoding="ascii")
    except OSError:
        pass


def keyboard_lang():
    """Язык активного набора Gboard: RU или EN."""
    try:
        result = subprocess.run(
            ["adb", "shell", "settings", "get", "secure",
             "selected_input_method_subtype"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return read_choice(LANG_FILE, "ru", ("ru", "en"))
    value = result.stdout.strip()
    if value == SUBTYPE_EN:
        return "en"
    if value == SUBTYPE_RU:
        return "ru"
    return read_choice(LANG_FILE, "ru", ("ru", "en"))


def set_keyboard_lang(value):
    adb("shell", "settings", "put", "secure",
        "selected_input_method_subtype", SUBTYPE_EN if value == "en" else SUBTYPE_RU)
    save_choice(LANG_FILE, value)


def adb(*args):
    subprocess.run(["adb", *args], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=False)


def refocus_scrcpy():
    subprocess.run(
        "xdotool search --onlyvisible --name 2510EPC8BG | head -n1 | "
        "xargs -r xdotool windowfocus",
        shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        check=False,
    )


def press(action):
    if action == "settings":
        # Сайдбар живёт в фоне, поэтому шестерёнка только посылает команду
        # «open». Никакого импорта PIL и первого render() в момент клика.
        lock = HERE / ".settings_lock"
        command = HERE / ".settings_cmd"
        pid = 0
        if lock.exists():
            try:
                pid = int(lock.read_text(encoding="ascii").strip())
            except (OSError, ValueError):
                pid = 0
        if not pid or not Path("/proc/%d" % pid).exists():
            lock.unlink(missing_ok=True)
            command.unlink(missing_ok=True)
            subprocess.Popen(["python3", str(HERE / "dock_settings.py"),
                              "--resident"],
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        try:
            command.write_text("open", encoding="ascii")
        except OSError:
            pass
        return

    if action == "exit":
        (HERE / ".dock_stop").write_text("stopped", encoding="ascii")
        try:
            (HERE / ".settings_cmd").write_text("quit", encoding="ascii")
        except OSError:
            pass
        subprocess.run(["pkill", "-x", "scrcpy"], check=False)
        # Панель закрывается сама: cleanup в start-dock.sh мог не выполниться.
        subprocess.run(["pkill", "-f", "[d]ock_bar[.]py"], check=False)
        return

    user = read_id(".user_id", "0")
    display = read_id(".display_id")
    if action in ("apps", "home"):
        # Поднимаем ту же оболочку без нового окна: home и apps — её страницы.
        adb("shell", "am", "start", "-n", APP_COMPONENT,
            "--es", "page", action,
            "--user", user, "--display", display)
    elif action == "desktop":
        # Полноэкранный Android-каталог (PC-режим) внутри dock-оболочки.
        # Нативный MIUI SECONDARY_HOME на этом устройстве даёт чёрный экран на scrcpy VD.
        adb("shell", "am", "start", "-n", APP_COMPONENT,
            "--user", user, "--display", display)
        # /desktop рендерится handler.sh из apps.tsv (все приложения).
        # Открываем через оболочку: WebView уже на 127.0.0.1:8765, навигация по URL.
        adb("shell", "am", "start", "-n", APP_COMPONENT,
            "--es", "page", "desktop",
            "--user", user, "--display", display)
    elif action.startswith("key/"):
        # Без -d событие уходит на физический экран 0, а не на док-дисплей.
        adb("shell", "input", "-d", display, "keyevent", action[4:])
    root.after(150, refocus_scrcpy)


def rounded(canvas, x0, y0, x1, y1, r, **kw):
    """Скруглённый прямоугольник без зависимости от PIL."""
    points = []
    for cx, cy, start in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                          (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for angle in range(start, start + 91, 15):
            rad = math.radians(angle)
            points.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
    return canvas.create_polygon(points, smooth=True, **kw)


def icon_back(canvas, cx, cy, color):
    canvas.create_line(cx - 8, cy, cx + 8, cy, fill=color, width=2.4,
                       capstyle="round")
    canvas.create_line(cx - 2, cy - 6, cx - 8, cy, cx - 2, cy + 6,
                       fill=color, width=2.4, capstyle="round", joinstyle="round")


def icon_home(canvas, cx, cy, color):
    canvas.create_line(cx - 9, cy - 1, cx, cy - 9, cx + 9, cy - 1,
                       fill=color, width=2.2, capstyle="round", joinstyle="round")
    canvas.create_line(cx - 7, cy - 2, cx - 7, cy + 8, cx + 7, cy + 8,
                       cx + 7, cy - 2, fill=color, width=2.2,
                       capstyle="round", joinstyle="round")
    canvas.create_rectangle(cx - 2.5, cy + 2, cx + 2.5, cy + 8,
                            outline=color, width=2)


def icon_apps(canvas, cx, cy, color):
    for ox in (-9, 1):
        for oy in (-9, 1):
            rounded(canvas, cx + ox, cy + oy, cx + ox + 8, cy + oy + 8,
                    2, fill=color, outline="")


def icon_exit(canvas, cx, cy, color):
    points = []
    for angle in range(-50, 231, 10):
        rad = math.radians(angle)
        points.extend((cx + 9 * math.cos(rad), cy + 9 * math.sin(rad)))
    canvas.create_line(*points, fill=color, width=2.4, smooth=True,
                       capstyle="round")
    canvas.create_line(cx, cy - 10, cx, cy - 1, fill=color, width=2.6,
                       capstyle="round")


def icon_gear(canvas, cx, cy, color):
    canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, outline=color, width=2)
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        canvas.create_line(cx + 5 * math.cos(rad), cy + 5 * math.sin(rad),
                           cx + 7.5 * math.cos(rad), cy + 7.5 * math.sin(rad),
                           fill=color, width=2, capstyle="round")


def icon_desktop(canvas, cx, cy, color):
    # Монитор/рабочий стол: полноценный Android-лаунчер в PC-режиме.
    canvas.create_rectangle(cx - 10, cy - 7, cx + 10, cy + 4,
                            outline=color, width=2)
    canvas.create_line(cx - 4, cy + 8, cx + 4, cy + 8,
                       fill=color, width=2, capstyle="round")
    canvas.create_line(cx, cy + 4, cx, cy + 8,
                       fill=color, width=2, capstyle="round")


ICONS = {
    "back": icon_back,
    "home": icon_home,
    "apps": icon_apps,
    "desktop": icon_desktop,
    "exit": icon_exit,
}

def region(name, x0, y0, x1, y1):
    click_regions.append((name, x0, y0, x1, y1))


def clock_texts(now):
    if clock_mode == "time":
        return (now.strftime("%H:%M"),
                "%s, %d %s" % (SHORT_DAYS[clock_lang][now.weekday()],
                               now.day, MONTHS_SHORT[clock_lang][now.month - 1]))
    if clock_mode == "date":
        return ("%d %s" % (now.day, MONTHS[clock_lang][now.month - 1]),
                "%s · %s" % (SHORT_DAYS[clock_lang][now.weekday()],
                             now.strftime("%H:%M")))
    if clock_mode == "week":
        monday = now.date() - timedelta(days=now.weekday())
        sunday = monday + timedelta(days=6)
        if monday.month == sunday.month:
            primary = "%d–%d %s" % (monday.day, sunday.day,
                                   MONTHS_SHORT[clock_lang][monday.month - 1])
        else:
            primary = "%d %s – %d %s" % (
                monday.day, MONTHS_SHORT[clock_lang][monday.month - 1],
                sunday.day, MONTHS_SHORT[clock_lang][sunday.month - 1])
        prefix = "неделя" if clock_lang == "ru" else "week"
        return (primary, "%s %d · %s" % (prefix, now.isocalendar()[1],
                                         now.strftime("%H:%M")))
    return (now.strftime("%d.%m.%Y"),
            "%s · %s" % (SHORT_DAYS[clock_lang][now.weekday()],
                         now.strftime("%H:%M")))


def draw_clock(now):
    rounded(canvas, 12, 5, 292, 41, 9, fill=BTN_BG, outline=EDGE)
    canvas.create_image(30, 23, image=dock_icons.photo("calendar", MUTED, 16))
    primary, secondary = clock_texts(now)
    canvas.create_text(46, 18, text=primary, fill=TEXT,
                       font=("Ubuntu", 14, "bold"), anchor="w")
    canvas.create_text(46, 33, text=secondary, fill=MUTED,
                       font=("Ubuntu", 10), anchor="w")
    if clock_mode == "time":
        canvas.create_text(104, 18, text=":" + now.strftime("%S"),
                           fill=ACCENT, font=("Ubuntu", 10, "bold"), anchor="w")

    mode_hover = hover == "clock_mode"
    rounded(canvas, 226, 13, 248, 33, 7,
            fill=BTN_HOVER if mode_hover else BTN_BG, outline="")
    dot_color = ICON_HOVER if mode_hover else MUTED
    for offset in (-4, 0, 4):
        canvas.create_oval(237 + offset - 1.5, 21.5, 237 + offset + 1.5, 24.5,
                           fill=dot_color)

    lang_hover = hover == "clock_lang"
    rounded(canvas, 254, 13, 284, 33, 8,
            fill=BTN_HOVER if lang_hover else BTN_BG, outline=EDGE)
    canvas.create_text(269, 23, text=clock_lang.upper(), fill=ACCENT,
                       font=("Ubuntu", 9, "bold"), anchor="center")

    region("clock_calendar", 12, 5, 220, 41)
    region("clock_mode", 226, 13, 248, 33)
    region("clock_lang", 254, 13, 284, 33)


def cal_text(x, y, value, size=11, color=TEXT, anchor="w", bold=False):
    cal_canvas.create_text(x, y, text=value, fill=color,
                           font=("Ubuntu", size, "bold") if bold else ("Ubuntu", size),
                           anchor=anchor)


def cal_region(name, x0, y0, x1, y1):
    cal_regions.append((name, x0, y0, x1, y1))


def draw_calendar():
    global cal_regions
    if cal_canvas is None:
        return
    cal_regions = []
    cal_canvas.delete("all")
    rounded(cal_canvas, 0, 0, 238, 190, 12, fill=CARD, outline=EDGE)
    cal_canvas.create_image(26, 24,
                            image=dock_icons.photo("back", TEXT, 16))
    cal_canvas.create_image(212, 24,
                            image=dock_icons.photo("chevron", TEXT, 16))
    title = "%s %d" % (MONTHS[clock_lang][cal_month - 1].capitalize(), cal_year)
    cal_text(119, 25, title, 14, TEXT, "center", True)
    cal_region("cal_prev", 14, 12, 38, 36)
    cal_region("cal_next", 200, 12, 224, 36)

    for index, name in enumerate(SHORT_DAYS[clock_lang]):
        cal_text(14 + (index + 0.5) * 30, 50, name, 9, MUTED, "center")
    now = datetime.now()
    weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(
        cal_year, cal_month)
    for row, week in enumerate(weeks):
        for col, number in enumerate(week):
            if not number:
                continue
            x0, y0 = 14 + col * 30, 58 + row * 20
            today = (cal_year == now.year and cal_month == now.month
                     and number == now.day)
            if today:
                rounded(cal_canvas, x0 + 1, y0, x0 + 29, y0 + 18, 5,
                        fill=TODAY_BG, outline=ACCENT)
            cal_text(x0 + 15, y0 + 10, str(number), 11,
                     ACCENT if today else TEXT, "center", today)
    hint = "Нажмите, чтобы закрыть" if clock_lang == "ru" else "Click to close"
    cal_text(119, 181, hint, 9, MUTED, "center")


def close_calendar():
    global calendar_open, cal_win, cal_canvas
    calendar_open = False
    if cal_win is not None:
        cal_win.destroy()
    cal_win = None
    cal_canvas = None


def shift_month(delta):
    global cal_year, cal_month
    cal_month += delta
    if cal_month < 1:
        cal_year, cal_month = cal_year - 1, 12
    elif cal_month > 12:
        cal_year, cal_month = cal_year + 1, 1


def on_cal_click(event):
    for name, x0, y0, x1, y1 in cal_regions:
        if x0 <= event.x <= x1 and y0 <= event.y <= y1:
            shift_month(-1 if name == "cal_prev" else 1)
            draw_calendar()
            return
    close_calendar()


def toggle_calendar():
    global calendar_open, cal_win, cal_canvas, cal_year, cal_month
    if calendar_open:
        close_calendar()
        return
    now = datetime.now()
    cal_year, cal_month = now.year, now.month
    calendar_open = True
    cal_win = tk.Toplevel(root)
    cal_win.overrideredirect(True)
    cal_win.attributes("-topmost", True)
    try:
        cal_win.attributes("-transparentcolor", OUTER)
    except tk.TclError:
        pass
    cal_win.configure(bg=OUTER)
    cal_canvas = tk.Canvas(cal_win, width=238, height=190, bg=OUTER,
                           highlightthickness=0, bd=0)
    cal_canvas.pack()
    cal_canvas.bind("<ButtonPress-1>", on_cal_click)
    cal_win.bind("<Escape>", lambda _event: close_calendar())
    cal_win.geometry("238x190+12+%d" % (SCREEN_HEIGHT - HEIGHT - 198))
    draw_calendar()


def cycle_clock_mode():
    global clock_mode
    clock_mode = CLOCK_MODES[(CLOCK_MODES.index(clock_mode) + 1) % len(CLOCK_MODES)]
    save_choice(MODE_FILE, clock_mode)
    redraw()


def toggle_keyboard_language():
    global clock_lang
    clock_lang = "en" if clock_lang == "ru" else "ru"
    set_keyboard_lang(clock_lang)
    redraw()
    if calendar_open:
        draw_calendar()


def tick():
    redraw()
    if calendar_open:
        draw_calendar()
    root.after(1000, tick)


total_width = len(BUTTONS) * BW + (len(BUTTONS) - 1) * GAP
start_x = (WIDTH - total_width) // 2
POS = {}
for index, (name, _action) in enumerate(BUTTONS):
    POS[name] = (start_x + index * (BW + GAP), (HEIGHT - BH) // 2, BW, BH)

GEAR_X, GEAR_Y = WIDTH - 190, HEIGHT // 2

root = tk.Tk()
root.overrideredirect(True)
root.geometry("%dx%d+0+%d" % (WIDTH, HEIGHT, SCREEN_HEIGHT - HEIGHT))
root.attributes("-topmost", True)
root.configure(bg=BG)

canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG,
                   highlightthickness=0, bd=0)
canvas.pack(fill="both", expand=True)

hover = None
pressed = None
battery_capacity = 0
battery_status = ""
click_regions = []
clock_mode = read_choice(MODE_FILE, "time", CLOCK_MODES)
clock_lang = keyboard_lang()
save_choice(LANG_FILE, clock_lang)
calendar_open = False
cal_win = None
cal_canvas = None
cal_regions = []
cal_year = 0
cal_month = 0


def redraw():
    global click_regions
    click_regions = []
    canvas.delete("all")
    canvas.create_line(0, 0, WIDTH, 0, fill=EDGE, width=2)

    draw_clock(datetime.now())
    canvas.create_line(312, 13, 312, HEIGHT - 13, fill=EDGE, width=1)

    separator = POS["exit"][0] - GAP // 2
    canvas.create_line(separator, 13, separator, HEIGHT - 13,
                       fill=EDGE, width=1)

    for name, _action in BUTTONS:
        x, y, width, height = POS[name]
        bg = BTN_ACTIVE if name == pressed else BTN_HOVER if name == hover else BTN_BG
        rounded(canvas, x, y, x + width, y + height, 10, fill=bg, outline="")
        color = ICON_HOVER if name in (hover, pressed) else ICON
        canvas.create_image(x + width / 2, y + height / 2,
                            image=dock_icons.photo(name, color))

    gear_bg = BTN_HOVER if hover == "settings" else BG
    rounded(canvas, GEAR_X - 14, GEAR_Y - 14, GEAR_X + 14, GEAR_Y + 14,
            9, fill=gear_bg, outline="")
    canvas.create_image(GEAR_X, GEAR_Y,
                        image=dock_icons.photo(
                            "gear", ICON_HOVER if hover == "settings" else MUTED))

    x0, y0, width, height = WIDTH - 150, 17, 26, 12
    canvas.create_rectangle(x0, y0, x0 + width, y0 + height,
                            outline=MUTED, width=1.5, tags="battery")
    canvas.create_rectangle(x0 + width + 1, y0 + 4, x0 + width + 3, y0 + 8,
                            fill=MUTED, tags="battery")
    level = min(100, max(0, battery_capacity))
    fill_width = max(1, int((width - 4) * level / 100))
    charge_color = "#55d68a" if battery_status.lower() in ("charging", "full") else "#e8b04b"
    canvas.create_rectangle(x0 + 2, y0 + 2, x0 + 2 + fill_width, y0 + height - 2,
                            fill=charge_color, tags="battery")
    canvas.create_text(x0 + width + 12, y0 + height / 2,
                       text="%s%% %s" % (battery_capacity, battery_status),
                       fill=MUTED, font=("Ubuntu", 10), anchor="w",
                       tags="battery")


def hit(event):
    for name, x0, y0, x1, y1 in click_regions:
        if x0 <= event.x <= x1 and y0 <= event.y <= y1:
            return name
    if (GEAR_X - 14 <= event.x <= GEAR_X + 14
            and GEAR_Y - 14 <= event.y <= GEAR_Y + 14):
        return "settings"
    for name, _action in BUTTONS:
        x, y, width, height = POS[name]
        if x <= event.x <= x + width and y <= event.y <= y + height:
            return name
    return None


def on_motion(event):
    global hover
    target = hit(event)
    canvas.configure(cursor="hand2" if target else "")
    if target != hover:
        hover = target
        redraw()


def on_leave(_event):
    global hover
    hover = None
    canvas.configure(cursor="")
    redraw()


def clear_pressed():
    global pressed
    pressed = None
    redraw()


def on_click(event):
    global pressed
    target = hit(event)
    if target is None:
        return
    if target == "clock_mode":
        cycle_clock_mode()
        return
    if target == "clock_lang":
        toggle_keyboard_language()
        return
    if target == "clock_calendar":
        toggle_calendar()
        return
    pressed = target
    redraw()
    root.after(120, clear_pressed)
    press(ACTION[target])


def refresh_battery():
    global battery_capacity, battery_status, clock_lang
    actual = keyboard_lang()
    if actual != clock_lang:
        clock_lang = actual
        save_choice(LANG_FILE, actual)
    try:
        capacity_path = Path("/sys/class/power_supply/BAT0/capacity")
        status_path = Path("/sys/class/power_supply/BAT0/status")
        battery_capacity = int(capacity_path.read_text().strip())
        battery_status = status_path.read_text().strip()
    except (OSError, ValueError):
        battery_capacity, battery_status = 0, "?"
    root.after(5000, refresh_battery)


canvas.bind("<Motion>", on_motion)
canvas.bind("<Leave>", on_leave)
canvas.bind("<ButtonPress-1>", on_click)

# Фоновый сайдбар запускается вместе с панелью, чтобы не платить 2,5 с
# за импорт PIL и первую отрисовку при первом нажатии на шестерёнку.
# Устаревшая команда quit от прошлого сеанса не должна убить новый процесс.
(HERE / ".settings_cmd").unlink(missing_ok=True)
subprocess.Popen(["python3", str(HERE / "dock_settings.py"), "--resident"],
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

refresh_battery()
tick()
root.mainloop()
