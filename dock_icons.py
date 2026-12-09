#!/usr/bin/env python3
"""Сглаженные иконки для Tk Canvas: рисуем в 4× и уменьшаем через LANCZOS."""

import io
import math
import tkinter as tk

from PIL import Image, ImageDraw

SCALE = 4
BASE = 24.0
_cache = {}


def _new(size):
    image = Image.new("RGBA", (size * SCALE, size * SCALE), (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def _line(draw, k, points, color, width):
    draw.line([(x * k, y * k) for x, y in points], fill=color,
              width=max(1, int(round(width * k))), joint="curve")


def _arc_points(cx, cy, radius, start, end, step=8):
    points = []
    for angle in range(start, end + 1, step):
        rad = math.radians(angle)
        points.append((cx + radius * math.cos(rad),
                       cy + radius * math.sin(rad)))
    return points


def _back(draw, k, color):
    _line(draw, k, [(21, 12), (4, 12)], color, 2.4)
    _line(draw, k, [(10, 6), (4, 12), (10, 18)], color, 2.4)


def _home(draw, k, color):
    _line(draw, k, [(3, 11), (12, 3), (21, 11)], color, 2.2)
    _line(draw, k, [(5, 10), (5, 20), (19, 20), (19, 10)], color, 2.2)
    _line(draw, k, [(10, 20), (10, 14), (14, 14), (14, 20)], color, 2.2)


def _apps(draw, k, color):
    for x, y in ((3, 3), (14, 3), (3, 14), (14, 14)):
        draw.rounded_rectangle((x * k, y * k, (x + 7) * k, (y + 7) * k),
                               radius=2 * k, fill=color)


def _exit(draw, k, color):
    _line(draw, k, _arc_points(12, 13, 9, -50, 230, 10), color, 2.4)
    _line(draw, k, [(12, 3), (12, 12)], color, 2.6)


def _gear(draw, k, color):
    draw.ellipse((8 * k, 8 * k, 16 * k, 16 * k), outline=color,
                 width=max(1, int(round(2 * k))))
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        _line(draw, k,
              [(12 + 5 * math.cos(rad), 12 + 5 * math.sin(rad)),
               (12 + 7.5 * math.cos(rad), 12 + 7.5 * math.sin(rad))],
              color, 2)


def _close(draw, k, color):
    _line(draw, k, [(6, 6), (18, 18)], color, 2.2)
    _line(draw, k, [(18, 6), (6, 18)], color, 2.2)


def _chevron(draw, k, color):
    _line(draw, k, [(10, 6), (16, 12), (10, 18)], color, 2.2)


def _check(draw, k, color):
    _line(draw, k, [(5, 12), (10, 17), (19, 7)], color, 2.4)


def _grid(draw, k, color):
    for x, y in ((4, 4), (14, 4), (4, 14), (14, 14)):
        draw.rounded_rectangle((x * k, y * k, (x + 6) * k, (y + 6) * k),
                               radius=1.4 * k, fill=color)


def _power(draw, k, color):
    _line(draw, k, _arc_points(12, 13, 8, -50, 230, 10), color, 3)
    _line(draw, k, [(12, 4), (12, 12)], color, 3)


def _calendar(draw, k, color):
    draw.rounded_rectangle((3 * k, 5 * k, 21 * k, 21 * k), radius=2 * k,
                           outline=color, width=max(1, int(round(2 * k))))
    _line(draw, k, [(3, 10), (21, 10)], color, 2)
    _line(draw, k, [(8, 3), (8, 7)], color, 2)
    _line(draw, k, [(16, 3), (16, 7)], color, 2)


def _wifi(draw, k, color):
    for radius in (9, 6, 3):
        _line(draw, k, _arc_points(12, 20, radius, 200, 340, 10),
              color, 2.4)
    draw.ellipse((10 * k, 18 * k, 14 * k, 22 * k), fill=color)


def _plus(draw, k, color):
    _line(draw, k, [(5, 12), (19, 12)], color, 2.4)
    _line(draw, k, [(12, 5), (12, 19)], color, 2.4)


def _minus(draw, k, color):
    _line(draw, k, [(5, 12), (19, 12)], color, 2.4)


def _desktop(draw, k, color):
    _line(draw, k, [(2, 4), (22, 4), (22, 16), (2, 16), (2, 4)], color, 2.2)
    _line(draw, k, [(9, 20), (15, 20)], color, 2.4)
    _line(draw, k, [(12, 16), (12, 20)], color, 2.4)


DRAW = {
    "back": _back,
    "home": _home,
    "apps": _apps,
    "exit": _exit,
    "gear": _gear,
    "close": _close,
    "chevron": _chevron,
    "check": _check,
    "grid": _grid,
    "wifi": _wifi,
    "calendar": _calendar,
    "power": _power,
    "plus": _plus,
    "minus": _minus,
    "desktop": _desktop,
}


def photo(name, color, size=24):
    """Возвращает PhotoImage с сглаженной иконкой; объекты кэшируются."""
    key = (name, color, size)
    if key not in _cache:
        image, draw = _new(size)
        DRAW[name](draw, size * SCALE / BASE, color)
        image = image.resize((size, size), Image.Resampling.LANCZOS)
        # Tk 8.6 умеет читать PNG напрямую — ImageTk на нетбуке не установлен.
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        _cache[key] = tk.PhotoImage(data=buffer.getvalue())
    return _cache[key]
