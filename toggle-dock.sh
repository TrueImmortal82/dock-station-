#!/bin/sh
# Ручной включить/выключить док, не трогая antiX.

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if pgrep -x scrcpy >/dev/null 2>&1; then
  touch "$SCRIPT_DIR/.dock_stop"
  pkill -x scrcpy
else
  # Пусть стартом управляет dock-loop: прямой вызов создавал второй сеанс.
  "$SCRIPT_DIR/launch-dock.sh"
fi
