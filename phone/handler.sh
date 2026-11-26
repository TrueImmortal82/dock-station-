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
root=/sdcard/dock
# Опрос версии идёт раз в секунду — не пишем его в лог, иначе файл разрастётся.
case "$path" in
  /version) ;;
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
    comp=$(cmd package resolve-activity --brief --user "$user_id" "$pkg" 2>/dev/null | tail -n 1)
    [ -n "$comp" ] && am start -n "$comp" --user "$user_id" --display "$display_id" >/dev/null 2>&1
    body_file="$root/empty.html"
    ;;
  /home)
    am start -n com.dockstation.menu/.MainActivity --es page home \
      --user "$user_id" --display "$display_id" >/dev/null 2>&1
    body_file="$root/empty.html"
    ;;
  /home.html)
    body_file="$root/home.html"
    ;;
  /key/*)
    input -d "$display_id" keyevent "${path#/key/}" >/dev/null 2>&1
    body_file="$root/empty.html"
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
