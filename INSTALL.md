# Установка и настройка dock-станции

**Языки:** [Русский](INSTALL.md) · [English](INSTALL.en.md)

Пошаговая инструкция для человека, который получил этот репозиторий и хочет
поднять такую же систему у себя. Историю решений и разделение «идея → реализация»
смотрите в [`PROJECT_HISTORY.md`](PROJECT_HISTORY.md), описание интерфейса — в
[`README.md`](README.md).

## 0. Что это и на чём проверялось

antiX **остаётся полноценной ОС**. Док — это полноэкранное окно `scrcpy` поверх
обычного рабочего стола, плюс тонкая Tk-панель снизу. Это не kiosk, не Alpine,
не замена WM и не контейнер.

| Компонент | Проверенная конфигурация |
| --- | --- |
| Нетбук | Asus Eee PC, 1024×600, Atom N270, GMA 950 |
| ОС | antiX 26.1 i686, X11 (IceWM), пользователь `user` |
| Android | POCO M8 Pro / HyperOS, Android 16 (SDK 36) |
| scrcpy | 3.3.4 (из `trixie-backports`) |
| Python | 3.13 + `tkinter` + `PIL` |
| Видео | h264, 30 fps, 3 Мбит/с, виртуальный дисплей `1024x600/140` |
| Профиль Android | основной, `--user 0` (не рабочий профиль 10) |

Более слабые CPU не стоит гнать выше 30 fps: в `dock.conf` есть запасной вариант
`DOCK_FPS=24`, `DOCK_BITRATE=2M`.

## 1. Пакеты на нетбуке

От имени обычного пользователя (не root):

```sh
sudo apt update
sudo apt install -y \
  git adb scrcpy \
  python3-tk python3-pil fonts-ubuntu \
  x11-xkb-utils x11-xserver-utils xdotool scrot \
  alsa-utils iproute2 sudo
```

`scrcpy` должен быть не старее 3.x: флаги `--new-display`,
`--display-ime-policy`, `--no-vd-destroy-content` и UHID-клавиатура проверены на
3.3.4. Если в репозиториях версия ниже:

```sh
echo 'deb http://deb.debian.org/debian trixie-backports main' | \
  sudo tee /etc/apt/sources.list.d/trixie-backports.list
sudo apt update
sudo apt -t trixie-backports install scrcpy
scrcpy --version
```

Дайте пользователю доступ к яркости и USB:

```sh
sudo usermod -aG video,audio,plugdev "$USER"
```

Выйдите и зайдите заново, чтобы группы применились.

## 2. Права на USB (если `adb devices` не видит телефон)

Посмотрите Vendor ID:

```sh
lsusb
```

Для Xiaomi/POCO обычно `2717`. Создайте правило:

```sh
sudo tee /etc/udev/rules.d/51-android.rules <<'EOF'
SUBSYSTEM=="usb", ATTR{idVendor}=="2717", GROUP="plugdev", MODE="0664"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Подключите кабель ещё раз. Проверка:

```sh
adb devices
```

Должно быть `xxxx  device`. Если `unauthorized` — на телефоне подтвердите
разрешение USB-отладки для этого компьютера.

## 3. Настройка телефона

1. «О телефоне» → 7 раз нажмите «Номер сборки» → включите «Для разработчиков».
2. Включите **USB-отладку**.
3. На Xiaomi/HyperOS дополнительно включите **«Установка через USB»** и при
   первом обновлении APK поставьте галочку «Запомнить выбор» → «Установить».
4. Установите Gboard с русским и английским языками. Раскладка физической
   клавиатуры Android («Клавиатура Android — scrcpy») должна быть русской:
   именно она определяет символы при UHID-вводе.
5. Кабель должен быть с данными, не только зарядный.

Проверка:

```sh
adb shell getprop ro.build.version.release
adb shell getprop ro.build.version.sdk
adb shell cat /sdcard/dock/display_id 2>/dev/null || echo 'ещё нет'
```

## 4. Клонирование и размещение

Проще всего положить репозиторий туда же, где он работал у автора:

```sh
git clone https://github.com/TrueImmortal82/dock-station-.git /home/user/dock-station
cd /home/user/dock-station
chmod +x ./*.sh ./phone/*.sh
```

Если клонируете в другой каталог, замените `/home/user/dock-station` на свой
путь в трёх `.desktop`-файлах:

- `dock-station.desktop` — автозапуск цикла ожидания кабеля;
- `ru-keyboard.desktop` — раскладка `us,ru` с переключением Ctrl+Shift;
- `desktop-icon.desktop` — иконка «Док-станция» на рабочем столе.

Установите их:

```sh
mkdir -p ~/.config/autostart ~/Desktop
cp dock-station.desktop ru-keyboard.desktop ~/.config/autostart/
cp desktop-icon.desktop ~/Desktop/
```

Перезайдите в сессию antiX (или перезагрузитесь), чтобы подхватились autostart
и раскладка.

## 5. Конфигурация

Откройте `dock.conf`:

```sh
DOCK_DISPLAY=1024x600/140   # разрешение/DPI виртуального Android-дисплея
DOCK_CODEC=h264             # Atom N270 не декодирует H.265/AV1
DOCK_FPS=30                 # предел: 30
DOCK_BITRATE=3M             # 2–3 Мбит/с достаточно
DOCK_USER=0                 # основной профиль Android
```

Для другой матрицы измените только `DOCK_DISPLAY`; остальные значения лучше не
поднимать. Профиль `10` не поддерживается: все `am start` идут с `--user 0`.

Системная локаль — `ru_RU.UTF-8`. В GUI раскладка задаётся
`set-ru-keyboard.sh`: `us,ru`, переключение **Ctrl+Shift** (Alt занят как MOD в
scrcpy). В консоли остаётся `us` — это нормально.

Сайдбар переключает Wi-Fi через `sudo ip link set wlan0 up/down`. Чтобы пароль
не запрашивался, добавьте правило (замените `user` и путь к `ip` на свои):

```sh
sudo visudo
# user ALL=(root) NOPASSWD: /usr/bin/ip link set wlan0 up, /usr/bin/ip link set wlan0 down
```

Если интерфейс называется не `wlan0`, поправьте его в `dock_settings.py`.

## 6. Оболочка меню (APK)

В комплекте уже лежит подписанный `phone/dock-menu.apk`. `start-dock.sh` сам
ставит его при первом запуске, если пакета `com.dockstation.menu` нет.

Проверить вручную:

```sh
adb shell pm list packages com.dockstation.menu
```

Пересобрать APK нужно только после правки `phoneapp/src/.../MainActivity.java`:

1. Откройте `phoneapp/build.ps1` в PowerShell и поправьте пути `$sdk`, `$bt`,
  `$jar`, `$jdk`, `$proj` под свой Android SDK 36 / build-tools 36.1.0 / JDK 21.
2. Запустите:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\phoneapp\build.ps1
   ```

3. Скопируйте получившийся `phoneapp/dock-menu.apk` ещё и в `phone/`: именно
  оттуда `start-dock.sh` делает `adb push`.

Ключ `phoneapp/dock.keystore` в git не кладётся: сценарий создаст его при
первой сборке. Если хотите свой ключ — замените пароли в `build.ps1`.

## 7. Первый запуск

Подключите кабель. Через 8–10 секунд должно появиться полноэкранное окно с
часами и погодой и нижняя панель. Либо запустите вручную:

```sh
cd /home/user/dock-station
./launch-dock.sh
```

`launch-dock.sh` только снимает флаг остановки; реальный старт делает
`dock-loop.sh`, уже запущенный через autostart. Не вызывайте `start-dock.sh`
вручную параллельно с ним — получится два сеанса.

Проверка состояния:

```sh
R=/home/user/dock-station
echo "scrcpy=$(pgrep -xc scrcpy || true) bar=$(pgrep -fc 'dock_bar[.]py' || true) settings=$(pgrep -fc 'dock_settings[.]py' || true)"
echo "display_id=$(cat $R/.display_id)"
cat "$R/dock.log"
adb shell 'ls -l /sdcard/dock; echo ---; cat /sdcard/dock/requests.log'
```

Ожидаемо: `scrcpy=1`, `bar=1`, `settings=1`, ненулевой `display_id`, а в
`requests.log` первыми идут `/home.html`, `/Ubuntu-R.ttf`, `/favicon.ico`.

Если запускаете из SSH, задайте окружение X вручную:

```sh
export DISPLAY=:0.0 XAUTHORITY=/home/user/.Xauthority
```

## 8. Что вы видите

- **Главная страница** открывается сама при каждом старте. Город, координаты и
  часовой пояс берутся через `ipwho.is`, погода — из Open-Meteo, часы и дата
  рисуются по этому поясу через `Intl.DateTimeFormat`. При отсутствии сети
  показывается последнее сохранённое значение из `localStorage`.
- **Нижняя панель**: «←» — `keyevent 4`, «дом» — главная страница, «сетка» —
  страница приложений, питание — закрыть док, шестерёнка — настройки. Подписей
  у кнопок нет. Обе страницы — один WebView внутри `com.dockstation.menu`, без
  Chrome, адресной строки и вкладок.
- **Настройки**: яркость шагами по 10%, громкость по 5%, заряд, Wi-Fi и выбор
  плиток. Сайдбар живёт в фоне и открывается за один кадр. Wi-Fi переключается
  только после подтверждения, поскольку SSH может оборваться.
- **Питание** убирает панель, сайдбар и `scrcpy`, даже если остался процесс от
  прежнего сеанса. После этого док не поднимется сам, пока кабель вставлен:
  чтобы запустить заново, нажмите иконку **«Док-станция»** на рабочем столе.
- **Отключение кабеля** возвращает обычный antiX; повторное подключение
  поднимает док заново. Старый WebView принудительно останавливается через
  `am force-stop`, поэтому страница не сжимается в левый верхний угол.

## 9. Свои плитки приложений

Каталог — `phone/apps.tsv`, формат:

```text
id|package|-icon-legacy-|Отображаемое имя
telegram|org.telegram.messenger|✈️|Telegram
```

Третье поле осталось от старой схемы и не используется: настоящая иконка берётся
по `id` из SVG-символа `<symbol id="i-ID">` в `phone/head.html` и из векторного
словаря `ICONS` в `dock_appicons.py`. Для нового приложения добавьте обе записи;
иначе панель настроек покажет иконку «файл» по умолчанию.

Выбранные плитки лежат в `apps_selected` (на нетбуке) и
`/sdcard/dock/apps_enabled` (на телефоне). Менять их удобнее в сайдбаре: выбор
сразу сохраняется и меню само обновляется по broadcast
`com.dockstation.menu.RELOAD`, без F5. В репозитории может быть как базовый
набор из шести приложений, так и расширенный пользователем — это нормально.

## 10. Обновление

```sh
cd /home/user/dock-station
git pull
```

Затем нажмите «Питание» в панели или создайте флаг остановки, чтобы не править
запущенный shell-скрипт на ходу:

```sh
printf stopped > .dock_stop
pkill -x scrcpy
sleep 3
```

После этого обновите файлы и нажмите иконку «Док-станция». Содержимое `phone/`
`start-dock.sh` заново пушит на телефон при каждом старте; правки Python-файлов
и `.sh` требуют перезапуска сеанса.

Перед коммитом:

```sh
sh -n ./*.sh
python3 -m py_compile ./*.py
git status --short
```

## 11. Если что-то пошло не так

| Симптом | Что проверить |
| --- | --- |
| `adb devices` пуст / `unauthorized` | USB-отладка, подтверждение на телефоне, udev-правило, кабель с данными |
| Док не стартует | `cat dock.log`, `adb get-state`, `scrcpy --version`, не выставлен ли `.dock_stop` |
| Чёрный экран вместо меню | `adb shell pm list packages com.dockstation.menu`, лог `scrcpy.log`, кодек h264 |
| Страница сжалась в левый верхний угол после USB | в `start-dock.sh` должен быть `adb shell am force-stop com.dockstation.menu` перед `am start` |
| Кнопка «Выход» оставляет панель | чистка должна делать `pkill -f '[d]ock_bar[.]py'`, а не `kill "$BAR_PID"`; старый `.settings_cmd` удаляется при старте панели |
| Сайдбар не открывается | `pgrep -af dock_settings`, содержимое `.settings_lock` и `.settings_cmd`; удалите зависший флаг и перезапустите док |
| «Приложения» тупят | сервер должен быть `nc -L`, генерация `.apps.html` — через temp-файл `$$` + `mv` |
| Русский не печатает | раскладка Gboard, `selected_input_method_subtype`, `--keyboard=uhid`, `input -d <display>`; X-раскладка здесь ни при чём |
| Нет города/погоды | телефон должен иметь интернет для `ipwho.is` и Open-Meteo; проверьте `curl` внутри `adb shell`; иначе останется кеш |
| Яркость не меняется | пользователь в группе `video`, путь `/sys/class/backlight/intel_backlight/brightness` |
| Wi-Fi не переключается | правило sudo для `ip link set wlan0 up/down`, интерфейс может называться иначе |

Не используйте `pkill -f 'scrcpy --new-display'`: шаблон совпадает с командной
строкой самого SSH-вызова и убивает собственный shell. Безопасные варианты:

```sh
pkill -x scrcpy
pkill -f '[d]ock-loop[.]sh'
pkill -f '[d]ock_bar[.]py'
pkill -f '[d]ock_settings[.]py'
```

## 12. Перед публикацией на git

В репозитории уже есть `.gitignore`: он исключает runtime-файлы
(`.dock_stop`, `.display_id`, `.settings_*`, логи), `__pycache__`, build-артефакты
и keystore. Проверьте, что в коммит не попали:

- `.dock_stop`, `.display_id`, `.user_id`, `.clock_mode`, `.clock_lang`;
- `dock.log`, `scrcpy.log`, `/sdcard/dock/requests.log`;
- `phoneapp/build/`, `*.idsig`, `*.keystore`, `__pycache__/`;
- ваши личные APK и скриншоты, если они не нужны другим.

Проект распространяется под лицензией MIT, файл [`LICENSE`](LICENSE) уже лежит
в репозитории. Никаких API-ключей не требуется: оба погодных сервиса публичные.
