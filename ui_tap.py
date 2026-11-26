#!/usr/bin/env python3
"""Find a node by text in the phone UI dump and tap its centre (display 0)."""
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

needle = sys.argv[1].lower()
do_tap = "--tap" in sys.argv

subprocess.run(["adb", "shell", "uiautomator", "dump", "/sdcard/ui_tap.xml"],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
xml = subprocess.run(["adb", "shell", "cat", "/sdcard/ui_tap.xml"],
                     capture_output=True, text=True, check=False).stdout
xml = xml[xml.find("<"):]
root = ET.fromstring(xml)

found = []
for node in root.iter("node"):
    text = (node.get("text") or node.get("content-desc") or "").lower()
    if needle in text:
        bounds = node.get("bounds", "")
        nums = [int(n) for n in re.findall(r"-?\d+", bounds)]
        if len(nums) == 4:
            found.append((text, (nums[0] + nums[2]) // 2, (nums[1] + nums[3]) // 2, bounds))

for text, x, y, bounds in found[:10]:
    print("%s  tap(%d,%d)  %s" % (text, x, y, bounds))

if found and do_tap:
    _, x, y, _ = found[0]
    subprocess.run(["adb", "shell", "input", "-d", "0", "tap", str(x), str(y)], check=False)
    print("tapped")
