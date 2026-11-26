#!/usr/bin/env python3
"""Quick check that the dock window is actually drawing something."""
import sys
from PIL import Image

image = Image.open(sys.argv[1]).convert("RGB")
pixels = list(image.getdata())
count = len(pixels)
average = tuple(sum(p[channel] for p in pixels) // count for channel in range(3))
nonblack = 100.0 * sum(1 for p in pixels if sum(p) > 30) / count
print("size:", image.size)
print("average RGB:", average)
print("non-black pixels: %.1f%%" % nonblack)
