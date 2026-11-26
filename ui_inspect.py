#!/usr/bin/env python3
"""Print a UI node and its ancestors with enabled/clickable state."""
import subprocess
import sys
import xml.etree.ElementTree as ET

needle = sys.argv[1].lower()
subprocess.run(["adb", "shell", "uiautomator", "dump", "/sdcard/ui_inspect.xml"],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
xml = subprocess.run(["adb", "shell", "cat", "/sdcard/ui_inspect.xml"],
                     capture_output=True, text=True, check=False).stdout
root = ET.fromstring(xml[xml.find("<"):])
parents = {child: parent for parent in root.iter() for child in parent}

for node in root.iter("node"):
    text = (node.get("text") or node.get("content-desc") or "").lower()
    if needle in text:
        chain = []
        cur = node
        while cur is not None:
            chain.append(cur)
            cur = parents.get(cur)
        for item in chain:
            print("%-12s enabled=%-5s clickable=%-5s text=%r bounds=%s"
                  % (item.get("class", "").split(".")[-1], item.get("enabled"),
                     item.get("clickable"), item.get("text") or "",
                     item.get("bounds")))
        print("---")
