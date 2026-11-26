#!/system/bin/sh
# Minimal HTTP handler for the dock page. Runs on the phone as the shell user.
# -L background-ет каждый запрос: обычный цикл с -l терял каждый третий
# запрос WebView, поэтому кнопка «Приложения» иногда не перезагружала меню.
cd /sdcard/dock || exit 1
exec /system/bin/nc -L -p 8765 -s 127.0.0.1 /system/bin/sh /sdcard/dock/handler.sh
