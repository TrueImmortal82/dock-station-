#!/usr/bin/env python3
"""Векторные иконки приложений и галочки для сайдбара: чёткий растр через PIL."""

import io

from PIL import Image, ImageDraw
import tkinter as tk

SCALE = 4
SIZE = 24
ACCENT = "#5da4ff"
BG = "#0d121b"
LINE = "#b9c9dd"

# Фигуры заданы в координатах 24×24: line/ellipse/rect/poly, последний аргумент — заливка.
ICONS = {
    "telegram": [("poly", [(21, 3), (2.5, 10.5), (7.2, 12.1), (9.1, 18), (11.4, 14.6), (16, 12.5)], None),
                 ("line", [(7.3, 13.4), (21.2, 2.8), (9.2, 16.1)], 1.5)],
    "youtube": [("rect", (2.5, 5, 21.5, 19), 4), ("poly", [(10, 9), (16, 12), (10, 15)], LINE)],
    "instapro": [("rect", (3, 3, 21, 21), 5), ("ellipse", (8, 8, 16, 16), None),
                 ("ellipse", (16.5, 5.5, 18.5, 7.5), LINE)],
    "instagram": [("rect", (3, 3, 21, 21), 5), ("ellipse", (8, 8, 16, 16), None),
                  ("ellipse", (16.5, 5.5, 18.5, 7.5), LINE)],
    "clock": [("ellipse", (3, 3, 21, 21), None), ("line", [(12, 6.5), (12, 12), (16, 14.5)], 1.8)],
    "files": [("poly", [(3, 6.5), (9, 6.5), (11, 9), (21, 9), (21, 18), (3, 18)], None)],
    "google_files": [("poly", [(3, 6.5), (9, 6.5), (11, 9), (21, 9), (21, 18), (3, 18)], None),
                     ("line", [(8, 13), (16, 13)], 1.4), ("line", [(8, 16), (13, 16)], 1.4)],
    "gmail": [("rect", (2.5, 5, 21.5, 19), 2), ("line", [(3, 6), (12, 13), (21, 6)], 1.8)],
    "camera": [("poly", [(3, 8), (7, 8), (9, 6), (15, 6), (17, 8), (21, 8), (21, 19), (3, 19)], None),
               ("ellipse", (8.5, 10, 15.5, 17), None)],
    "gallery": [("rect", (3, 4, 21, 20), 2), ("ellipse", (7, 7.5, 10, 10.5), LINE),
                ("line", [(4, 17), (9, 12), (13, 16), (16, 13), (20, 17)], 1.6)],
    "calendar": [("rect", (3, 5, 21, 21), 2), ("line", [(3, 10), (21, 10)], 1.6),
                 ("line", [(8, 3), (8, 7), (16, 3), (16, 7)], 1.6)],
    "maps": [("poly", [(3, 6), (9, 4), (15, 6), (21, 4), (21, 18), (15, 20), (9, 18), (3, 20)], None),
             ("line", [(9, 4), (9, 18), (15, 6), (15, 20)], 1.4),
             ("ellipse", (10.5, 10, 13.5, 13), LINE)],
    "music": [("line", [(9, 18), (9, 6), (20, 4), (20, 16)], 1.8),
              ("ellipse", (6, 15, 12, 21), None), ("ellipse", (17, 13, 23, 19), None)],
    "youtube_music": [("ellipse", (3, 3, 21, 21), None),
                      ("line", [(10, 16), (10, 8), (16, 6.5), (16, 15)], 1.7),
                      ("ellipse", (8.5, 14.5, 11.5, 17.5), LINE),
                      ("ellipse", (14.5, 13, 17.5, 16), LINE)],
    "vlc": [("poly", [(12, 3), (19, 10), (19, 16), (22, 21), (2, 21), (5, 16), (5, 10)], None),
            ("poly", [(10, 10), (15, 13), (10, 16)], LINE)],
    "notes": [("poly", [(5, 3), (19, 3), (19, 21), (12, 18), (5, 21)], None),
              ("line", [(8, 8), (16, 8), (8, 12), (16, 12)], 1.4)],
    "calculator": [("rect", (4, 2.5, 20, 21.5), 2), ("rect", (7, 7, 17, 10), 1),
                   ("ellipse", (6.5, 13, 9.5, 16), LINE), ("ellipse", (11.5, 13, 14.5, 16), LINE),
                   ("ellipse", (16.5, 13, 19.5, 16), LINE)],
    "weather": [("ellipse", (5, 5, 11, 11), None),
                ("line", [(8, 2), (8, 3.5), (2, 8), (3.5, 8), (12, 8), (13.5, 8), (5, 11), (6, 12)], 1.2),
                ("poly", [(7, 18), (9, 13), (14, 12), (16, 14), (21, 14), (19, 18)], None)],
    "messages": [("poly", [(4, 4), (20, 4), (20, 16), (9, 16), (4, 20)], None),
                 ("line", [(8, 9), (16, 9), (8, 12), (13, 12)], 1.4)],
    "contacts": [("rect", (4, 3, 20, 21), 2), ("ellipse", (9, 7, 15, 13), None),
                 ("line", [(7, 18), (9, 15), (12, 14), (15, 15), (17, 18)], 1.4)],
    "settings": [("ellipse", (8.5, 8.5, 15.5, 15.5), None),
                 ("line", [(12, 2), (12, 5), (12, 19), (12, 22), (2, 12), (5, 12), (19, 12), (22, 12),
                           (5, 5), (7, 7), (17, 17), (19, 19), (19, 5), (17, 7), (7, 17), (5, 19)], 1.4)],
    "keep": [("poly", [(9, 3), (15, 3), (14, 9), (18, 12), (18, 14), (6, 14), (6, 12), (10, 9)], None),
             ("line", [(12, 14), (12, 21)], 1.8)],
    "ampere": [("rect", (3, 7, 20, 17), 2), ("rect", (20, 10, 23, 14), 1),
               ("line", [(7, 10), (7, 14), (11, 10), (11, 14), (15, 10), (15, 14)], 1.4)],
    "scanner": [("line", [(4, 8), (4, 5), (7, 5), (17, 5), (20, 5), (20, 8), (20, 16), (20, 19), (17, 19),
                          (7, 19), (4, 19), (4, 16)], 1.6),
                ("line", [(4, 12), (20, 12)], 1.6)],
    "pdf": [("poly", [(6, 2), (14, 2), (18, 6), (18, 22), (6, 22)], None),
            ("line", [(14, 2), (14, 6), (18, 6)], 1.4),
            ("line", [(9, 13), (15, 13), (9, 17), (15, 17)], 1.4)],
    "office": [("line", [(4, 3), (4, 20), (21, 20)], 1.6),
               ("rect", (7, 12, 10, 20), 0), ("rect", (12, 8, 15, 20), 0), ("rect", (17, 5, 20, 20), 0)],
    "recorder": [("rect", (9, 3, 15, 14), 3), ("line", [(5, 12), (5, 14), (19, 14), (19, 12)], 1.6),
                 ("line", [(12, 14), (12, 19), (8, 21), (16, 21)], 1.6)],
    "midrop": [("line", [(12, 16), (12, 4), (7, 9), (12, 4), (17, 9)], 1.8),
               ("line", [(4, 16), (4, 19), (20, 19), (20, 16)], 1.8)],
}

_cache = {}


def _render(operation, draw, k, color):
    kind, data = operation[0], operation[1]
    # У poly третий элемент — заливка, у rect — радиус, у line — толщина.
    if kind in ("poly", "rect", "ellipse"):
        stroke = 1.8
    else:
        stroke = operation[2] if len(operation) > 2 else 1.8
    width = max(1, int(round(stroke * k)))
    if kind == "line":
        draw.line([(x * k, y * k) for x, y in data], fill=color, width=width, joint="curve")
    elif kind == "ellipse":
        fill = operation[2] if len(operation) > 2 and isinstance(operation[2], str) else None
        box = [v * k for v in data]
        if fill:
            draw.ellipse(box, fill=fill)
        else:
            draw.ellipse(box, outline=color, width=width)
    elif kind == "rect":
        x0, y0, x1, y1 = data
        radius = operation[2] if len(operation) > 2 else 0
        draw.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), radius=radius * k,
                               outline=color, width=width)
    elif kind == "poly":
        fill = operation[2] if len(operation) > 2 and operation[2] else None
        draw.line([(x * k, y * k) for x, y in data + [data[0]]], fill=color, width=width, joint="curve")
        if fill:
            draw.polygon([(x * k, y * k) for x, y in data], fill=fill)


def _photo(key, painter, size=SIZE):
    if key not in _cache:
        image = Image.new("RGBA", (size * SCALE, size * SCALE), (0, 0, 0, 0))
        painter(ImageDraw.Draw(image), SCALE)
        image = image.resize((size, size), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        _cache[key] = tk.PhotoImage(data=buffer.getvalue())
    return _cache[key]


def app_icon(app_id, color):
    operations = ICONS.get(app_id, ICONS["files"])
    return _photo(("app", app_id, color),
                  lambda d, k: [_render(op, d, k, color) for op in operations])


def checkbox(checked):
    def paint(d, k):
        if checked:
            d.ellipse((1 * k, 1 * k, 22 * k, 22 * k), fill=ACCENT)
            d.line([(6 * k, 11.5 * k), (10 * k, 15.5 * k), (17.5 * k, 7.5 * k)],
                   fill=BG, width=3 * k, joint="curve")
        else:
            d.ellipse((1 * k, 1 * k, 22 * k, 22 * k), fill="#1b2534",
                      outline=LINE, width=2 * k)
    return _photo(("check", checked), paint)
