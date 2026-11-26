#!/bin/sh
# Ждёт подключения телефона по USB, запускает док, после отключения
# возвращает пользователя в обычный рабочий стол antiX.

set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
LOG="$SCRIPT_DIR/dock.log"

log() {
  printf '%s %s\n' "$(date '+%F %T')" "$*" >> "$LOG"
}

log "dock loop started"

off_count=0

while :; do
  if pgrep -x scrcpy >/dev/null 2>&1; then
    sleep 5
    continue
  fi

  state=$(adb get-state 2>/dev/null || true)

  # Пользователь нажал «Выход»: не перезапускаем док, пока кабель вставлен.
  # Короткие просадки adb не считаем отключением — иначе флаг сбрасывался
  # сразу после выхода и сеанс поднимался сам.
  if [ -f "$SCRIPT_DIR/.dock_stop" ]; then
    if [ "$state" = "device" ]; then
      off_count=0
    else
      off_count=$((off_count + 1))
      [ "$off_count" -ge 3 ] && rm -f "$SCRIPT_DIR/.dock_stop"
    fi
    # Иконка на рабочем столе снимает флаг — подхватить запуск в течение 2 с.
    sleep 2
    continue
  fi
  off_count=0

  if [ "$state" = "device" ]; then
    log "phone connected, starting scrcpy"
    "$SCRIPT_DIR/start-dock.sh" >> "$LOG" 2>&1 || log "scrcpy exited with error"
    log "session ended, back to antiX"
    sleep 3
  else
    sleep 2
  fi
done
