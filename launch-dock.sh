#!/bin/sh
# Запуск дока с рабочего стола antiX после того, как он был закрыт.
# Не стартует scrcpy напрямую: это делает dock-loop, иначе возможны два сеанса.

R=/home/user/dock-station
rm -f "$R/.dock_stop"

if ! pgrep -f '[d]ock-loop[.]sh' >/dev/null 2>&1; then
  export DISPLAY=${DISPLAY:-:0.0}
  export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
  nohup "$R/dock-loop.sh" >/dev/null 2>&1 &
fi
