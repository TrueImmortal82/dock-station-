#!/system/bin/sh
# Minimal HTTP handler for the dock page. Runs on the phone as the shell user.
IFS= read -r request || exit 0
while IFS= read -r header; do
  # Пустая строка (или один CR) означает конец заголовков.
  case "$header" in *:*) ;; *) break ;; esac
done

path=${request#* }
path=${path%% *}
path=${path%%\?*}
root=${DOCK_ROOT:-/sdcard/dock}
# Частые опросы не пишем в лог, иначе файл разрастётся.
case "$path" in
  /version|/recent.json) ;;
  *) printf '%s\n' "$path" >> "$root/requests.log" 2>/dev/null || true ;;
esac
user_id=$(cat "$root/user_id" 2>/dev/null || echo 0)
display_id=$(cat "$root/display_id" 2>/dev/null || echo 0)
ctype=

case "$path" in
  /|/index.html|/apps)
    # Плитки строятся из каталога apps.tsv с учётом выбора в настройках.
    # -L обрабатывает запросы параллельно, поэтому генерируем в свой temp-файл
    # и подменяем готовый за один шаг — иначе два запроса порезали бы HTML.
    gen="$root/.apps.html.$$"
    cat "$root/head.html" > "$gen"
    while IFS='|' read -r app_id pkg icon name; do
      [ -z "$app_id" ] && continue
      if grep -qxF "$app_id" "$root/apps_enabled" 2>/dev/null; then
        printf '<div class="app" data-pkg="%s"><div class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><use href="#i-%s"/></svg></div><div class="name">%s</div></div>\n' \
          "$pkg" "$app_id" "$name" >> "$gen"
      fi
    done < "$root/apps.tsv"
    cat "$root/tail.html" >> "$gen"
    mv -f "$gen" "$root/.apps.html" 2>/dev/null || {
      cp "$gen" "$root/.apps.html"
      rm -f "$gen"
    }
    body_file="$root/.apps.html"
    ;;
  /launch/*)
    pkg=${path#/launch/}
    case "$pkg" in ''|*[!a-zA-Z0-9_.]*) exit 1 ;; esac
    case "$display_id" in ''|0|*[!0-9]*) exit 1 ;; esac
    awk -F'|' -v p="$pkg" '$2==p{found=1} END{exit !found}' "$root/apps.tsv" || exit 1
    comp=$(cmd package resolve-activity --brief --user "$user_id" -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p "$pkg" 2>/dev/null | tail -n 1)
    case "$comp" in "$pkg"/*) ;; *) exit 1 ;; esac
    am start --user "$user_id" --display "$display_id" --windowingMode 1 -n "$comp" >/dev/null 2>&1 || exit 1
    # Запоминаем последние запуски для домашней страницы (без дублей, максимум 6).
    line=$(awk -F'|' -v p="$pkg" '$2==p{print $1 "|" $2 "|" $3 "|" $4; exit}' "$root/apps.tsv" 2>/dev/null)
    if [ -n "$line" ]; then
      tmp="$root/.recent.tmp"
      printf '%s\n' "$line" > "$tmp"
      [ -f "$root/recent.tsv" ] && awk -F'|' -v p="$pkg" '$2!=p && NR<=8' "$root/recent.tsv" >> "$tmp"
      head -n 6 "$tmp" > "$root/recent.tsv" 2>/dev/null || cp "$tmp" "$root/recent.tsv"
      rm -f "$tmp"
    fi
    body_file="$root/empty.html"
    ;;
  /home|/catalog)
    page=home
    [ "$path" = /catalog ] && page=desktop
    am start -n com.dockstation.menu/.MainActivity --es page "$page" \
      --user "$user_id" --display "$display_id" >/dev/null 2>&1
    body_file="$root/empty.html"
    ;;
  /desktop)
    # Полноэкранный PC-режим: каталог всех Android-приложений (горизонтальная сетка).
    # Нативный MIUI SECONDARY_HOME на этом устройстве даёт чёрный экран на scrcpy VD.
    gen="$root/.desktop.html.$$"
    cat "$root/head.html" > "$gen"
    while IFS='|' read -r app_id pkg icon name; do
      [ -z "$app_id" ] && continue
      printf '<div class="app" data-pkg="%s"><div class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><use href="#i-%s"/></svg></div><div class="name">%s</div></div>\n' \
        "$pkg" "$app_id" "$name" >> "$gen"
    done < "$root/apps.tsv"
    cat "$root/tail.html" >> "$gen"
    mv -f "$gen" "$root/.desktop.html" 2>/dev/null || { cp "$gen" "$root/.desktop.html"; rm -f "$gen"; }
    body_file="$root/.desktop.html"
    ;;
  /home.html)
    body_file="$root/home.html"
    ;;
  /key/*)
    [ -z "$DOCK_ROOT" ] || exit 1
    input -d "$display_id" keyevent "${path#/key/}" >/dev/null 2>&1
    body_file="$root/empty.html"
    ;;
  /recent.json)
    # Недавние запуски для домашней страницы.
    tmp="$root/.recent.json.$$"
    printf '[' > "$tmp"
    sep=""
    if [ -f "$root/recent.tsv" ]; then
      while IFS='|' read -r app_id pkg icon name; do
        [ -z "$pkg" ] && continue
        # JSON-экранирование минимальное: имена в каталоге без кавычек/слэшей.
        printf '%s{"id":"%s","pkg":"%s","icon":"%s","name":"%s"}' "$sep" "$app_id" "$pkg" "$icon" "$name" >> "$tmp"
        sep=","
      done < "$root/recent.tsv"
    fi
    printf ']' >> "$tmp"
    mv -f "$tmp" "$root/.recent.json" 2>/dev/null || { cp "$tmp" "$root/.recent.json"; rm -f "$tmp"; }
    body_file="$root/.recent.json"
    ctype="application/json; charset=utf-8"
    ;;
  /version)
    # Страница меню опрашивает этот файл и сама перезагружается после включения плитки.
    cksum "$root/apps_enabled" 2>/dev/null > "$root/.apps.version" || echo none > "$root/.apps.version"
    body_file="$root/.apps.version"
    ctype="text/plain; charset=utf-8"
    ;;
  /Ubuntu-R.ttf)
    body_file="$root/Ubuntu-R.ttf"
    ctype="font/ttf"
    ;;
  /pixel.ttf)
    body_file="$root/pixel.ttf"
    ctype="font/ttf"
    ;;
  *)
    body_file="$root/404.html"
    ;;
esac

if [ -f "$body_file" ]; then
  length=$(wc -c < "$body_file")
else
  body_file="$root/404.html"
  length=0
fi
printf 'HTTP/1.1 200 OK\r\nContent-Type: %s\r\nCache-Control: no-store\r\nContent-Length: %s\r\nConnection: close\r\n\r\n' "${ctype:-text/html; charset=utf-8}" "$length"
[ -f "$body_file" ] && cat "$body_file"
