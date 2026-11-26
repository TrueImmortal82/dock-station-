#!/usr/bin/env python3
"""Чёткий текст на Tk Canvas: FreeType рисует ровно в пикселях, без дробного tk scaling."""

import io

from PIL import Image, ImageDraw, ImageFont
import tkinter as tk

FONT_REGULAR = "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf"

_cache = {}


def pixels(size):
    """Tk scaling 1.338 превращал 14 pt в 18.7 px; рисуем целым числом пикселей."""
    return max(9, int(round(size * 4 / 3)))


def photo(text, size, color, bold=False):
    key = (text, size, color, bold)
    if key not in _cache:
        font = ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)
        box = font.getbbox(text)
        width = max(1, box[2] - box[0] + 4)
        height = max(1, box[3] - box[1] + 4)
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        ImageDraw.Draw(image).text((2 - box[0], 2 - box[1]), text,
                                   font=font, fill=color)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        _cache[key] = tk.PhotoImage(data=buffer.getvalue())
    return _cache[key]


def draw(canvas, x, y, text, size, color, anchor="w", bold=False):
    image = photo(text, pixels(size), color, bold)
    width, height = image.width(), image.height()
    if anchor == "center":
        left, top = x - width / 2, y - height / 2
    elif anchor == "e":
        left, top = x - width, y - height / 2
    elif anchor == "n":
        left, top = x - width / 2, y
    else:
        left, top = x, y - height / 2
    return canvas.create_image(int(round(left)), int(round(top)),
                               image=image, anchor="nw")
