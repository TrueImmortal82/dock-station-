#!/bin/sh
# Полноэкранный док-режим внутри antiX:
# виртуальный экран Android, меню всех приложений внутри телефона, панель кнопок в antiX.

set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$SCRIPT_DIR/dock.conf"

export DISPLAY=${DISPLAY:-:0.0}
export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
export DOCK_USER="${DOCK_USER:-0}"

# Сглаживание шрифтов без засечек в стиле ClearType.
if [ -f "$SCRIPT_DIR/dock.Xresources" ]; then
  xrdb -merge "$SCRIPT_DIR/dock.Xresources" >/dev/null 2>&1 || true
fi

LOG="$SCRIPT_DIR/scrcpy.log"
DISPLAY_ID_FILE="$SCRIPT_DIR/.display_id"
USER_ID_FILE="$SCRIPT_DIR/.user_id"
PHONE_DIR=/sdcard/dock

SERVER_PID=""
DOCK_PID=""
BAR_PID=""
CLOCK_PID=""
id=""

cleanup() {
  [ -n "$BAR_PID" ] && kill "$BAR_PID" 2>/dev/null || true
  [ -n "$DOCK_PID" ] && kill "$DOCK_PID" 2>/dev/null || true
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  # Осиротевшие панели от прошлых сеансов не должны оставаться на экране.
  pkill -f '[d]ock_bar[.]py' 2>/dev/null || true
  adb shell pkill -x nc >/dev/null 2>&1 || true
  if [ -f "$SCRIPT_DIR/.settings_lock" ]; then
    printf quit > "$SCRIPT_DIR/.settings_cmd" 2>/dev/null || true
    kill "$(cat "$SCRIPT_DIR/.settings_lock")" 2>/dev/null || true
  fi
  rm -f "$DISPLAY_ID_FILE"
}
trap cleanup EXIT INT TERM

# Горизонтальный режим и свободные окна в профиле Android.
adb shell settings put --user "$DOCK_USER" system accelerometer_rotation 0 >/dev/null 2>&1 || true
adb shell settings put --user "$DOCK_USER" global enable_freeform_support 1 >/dev/null 2>&1 || true
adb shell settings put --user "$DOCK_USER" global force_activities_on_desktop_apps 1 >/dev/null 2>&1 || true
adb shell settings put --user "$DOCK_USER" global navigation_mode 0 >/dev/null 2>&1 || true

# Страница приложений и мини-сервер живут внутри телефона.
adb shell mkdir -p "$PHONE_DIR" >/dev/null 2>&1 || true
adb shell pkill -x nc >/dev/null 2>&1 || true
adb push "$SCRIPT_DIR/phone/." "$PHONE_DIR/" >/dev/null 2>&1 || true
# Выбор плиток, сделанный в настройках, переживает перезапуск дока.
if [ -f "$SCRIPT_DIR/apps_selected" ]; then
  adb push "$SCRIPT_DIR/apps_selected" "$PHONE_DIR/apps_enabled" >/dev/null 2>&1 || true
fi

printf '%s\n' "$DOCK_USER" > "$USER_ID_FILE"
adb push "$USER_ID_FILE" "$PHONE_DIR/user_id" >/dev/null 2>&1 || true
printf '0\n' > "$DISPLAY_ID_FILE"
adb push "$DISPLAY_ID_FILE" "$PHONE_DIR/display_id" >/dev/null 2>&1 || true

nohup adb shell sh "$PHONE_DIR/http_server.sh" >> "$SCRIPT_DIR/dock.log" 2>&1 &
SERVER_PID=$!
sleep 2

# Виртуальный дисплей 1:1 под матрицу нетбука; звук/видео/ввод даёт scrcpy-server.
: > "$LOG"
scrcpy \
  --new-display="$DOCK_DISPLAY" \
  --video-codec="$DOCK_CODEC" \
  --max-fps="$DOCK_FPS" \
  --video-bit-rate="$DOCK_BITRATE" \
  --keyboard=uhid \
  --mouse=sdk \
  --display-ime-policy=hide \
  --no-vd-destroy-content \
  --fullscreen \
  --turn-screen-off \
  >> "$LOG" 2>&1 &
DOCK_PID=$!

i=0
while [ "$i" -lt 30 ]; do
  id=$(grep -oE 'id=[0-9]+' "$LOG" | head -n1 | cut -d= -f2)
  [ -n "$id" ] && break
  sleep 1
  i=$((i + 1))
done

if [ -n "$id" ]; then
  printf '%s\n' "$id" > "$DISPLAY_ID_FILE"
  adb push "$DISPLAY_ID_FILE" "$PHONE_DIR/display_id" >/dev/null 2>&1 || true
  # Оболочка меню — отдельное приложение на телефоне, не вкладка Chrome.
  if ! adb shell pm list packages com.dockstation.menu | grep -q com.dockstation.menu; then
    adb install -r "$SCRIPT_DIR/phone/dock-menu.apk" >/dev/null 2>&1 || true
  fi
  if adb shell pm list packages com.dockstation.menu | grep -q com.dockstation.menu; then
    # Старый WebView привязан к предыдущему виртуальному дисплею: без
    # force-stop он открывается в левом верхнем углу маленьким окном.
    adb shell am force-stop com.dockstation.menu >/dev/null 2>&1 || true
    adb shell am start -n com.dockstation.menu/.MainActivity \
      --es page home --user "$DOCK_USER" --display "$id" >/dev/null 2>&1 || true
  else
    adb shell am start -a android.intent.action.VIEW \
      -d http://127.0.0.1:8765/home.html -p com.android.chrome \
      --user "$DOCK_USER" --display "$id" >/dev/null 2>&1 || true
  fi
fi

python3 "$SCRIPT_DIR/dock_bar.py" >> "$SCRIPT_DIR/dock.log" 2>&1 &
BAR_PID=$!

wait "$DOCK_PID"
