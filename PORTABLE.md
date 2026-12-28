# Dock Station на компьютере

## Windows — один дисплей Android

1. Установите [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) и [scrcpy](https://github.com/Genymobile/scrcpy) с поддержкой виртуальных дисплеев. Добавьте их каталоги в PATH. Проверено со scrcpy 5.0.1.
2. Подключите телефон по USB и разрешите отладку на этом компьютере. Нужен исходный **Dock Menu** (com.dockstation.menu). Если он уже установлен, повторная установка не нужна. Для нового устройства используйте команду `adb install phone/dock-menu.apk`.
3. Запустите **dist/DockStation.exe**, выберите устройство и разрешение, нажмите «Запустить». При запуске из исходников используйте Dock.cmd с Python 3.9+ и Tk. Для сборки установите PyInstaller и выполните `python -m PyInstaller DockStation.spec`.
4. Сначала откроется домашняя страница с часами, погодой и недавними приложениями. Нажмите «Приложения», чтобы открыть каталог, или «Домой», чтобы вернуться на стартовую страницу. «Избранное» показывает плитки из apps_enabled. Чтобы завершить сеанс, нажмите «Остановить».

По умолчанию выбран режим «Авто · по размеру окна». Он требует scrcpy с поддержкой --flex-display и --render-fit (проверено на 5.0.1). Android меняет разрешение вслед за областью видео в Windows, а при повороте весь кадр вписывается с сохранением пропорций. Битрейт видео в этом режиме — 32 Мбит/с. Для приложений MIUI с мелкими или обрезанными кнопками оставлен профиль «Планшет» (2880×2160, 400 dpi). Для приложений с фиксированной вертикальной ориентацией можно остановить сеанс и выбрать «Телефон» (1280×2772, 520 dpi). Full HD снижает нагрузку, но на некоторых устройствах MIUI может обрезать элементы. При несовпадении пропорций появляются поля по краям. Windows автоматически подгоняет область видео под окно, оставляя панель управления видимой.

Windows передаёт клавиатуру UHID и мышь, показывает scrcpy внутри окна и выводит системный звук Android через динамики ПК. Звук относится ко всему телефону. Сервисы с защищённым содержимым могут ограничивать видео и звук. В режиме Android нет автоматического переключения на основной экран.

Сервер меню работает на телефоне на 127.0.0.1:8765. Рабочие файлы находятся в /data/local/tmp/dock-station-win. Каталог строится на телефоне. Для незнакомых пакетов выводится имя пакета. Одновременно не запускайте второй док на этом же телефоне.

Опция «Погасить экран телефона» выключает физический экран. Она не заменяет блокировку PIN-кодом. При системной блокировке Android может скрыть содержимое виртуального дисплея. Разблокируйте телефон штатно, если система требует этого. Клиент не отключает защиту.

## Отдельная панель Python для Linux и macOS

Запуск через `python3 dock_portable.py` использует отдельное окно управления и не требует Dock Menu.

1. Установите Python 3.9+ с Tk, [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) и [scrcpy](https://github.com/Genymobile/scrcpy). Добавьте каталоги с adb и scrcpy в PATH. Проверьте команды `adb version` и `scrcpy --version`. Нужны опции `--list-apps` и `--new-display`. Проверенная версия scrcpy — 5.0.1.
2. Подключите разблокированный телефон по USB и подтвердите запрос отладки. В выводе `adb devices` рядом с серийным номером должно быть `device`.
3. В Linux и macOS из папки проекта выполните `python3 dock_portable.py`. Если не найден tkinter, установите Tk для используемого Python. В Debian и Ubuntu пакет называется `python3-tk`.
4. Выберите телефон и профиль, затем нажмите **Запустить**. По умолчанию используется HD, 30 кадров/с, звук выключен. Для физической клавиатуры с русской раскладкой включите UHID и выберите раскладку в Android.
5. Нажмите на плитку, чтобы открыть приложение. Сеанс можно запустить сразу из плитки. Для поиска используйте Ctrl+F, для запуска первого результата — Enter, для очистки — Esc. Звёздочка на плитке меняет избранное, кнопка «★ Избранное» включает фильтр.

Если телефон не поддерживает виртуальный экран или приложение открывается только на основном дисплее, остановите сеанс и выберите **Зеркало телефона**. В этом режиме команды действуют на основной экран. Кнопка «Домой» отправляет системную клавишу Android. На виртуальном экране может отсутствовать системный лаунчер.

После переподключения нажмите **Обновить**. Профиль, параметры звука и клавиатуры и общий список избранного хранятся в `~/.dock-station.json` в домашней папке пользователя компьютера.

## English

Install Python 3.9+ with Tk, adb and scrcpy with support for `--list-apps` and `--new-display`. Put both executables on PATH. Enable USB debugging, connect the Android phone and approve the computer. Verify that `adb devices` shows the device as online.

Windows uses **dist/DockStation.exe** with the original Android Dock Menu package (com.dockstation.menu), scrcpy and adb. Select a phone and click Запустить. The Android launcher and apps share the embedded display. Audio is routed to the PC. Turning off the physical panel does not disable Android device locking. The separate Python controller for Linux and macOS is available via `python3 dock_portable.py`.

## Tests

- `python -m unittest discover` runs offline.
- `python smoke_local.py SERIAL [PACKAGE]` creates a temporary virtual display on a connected phone and optionally launches an installed app. The session closes after the check. Use a disposable app session.
- Tested on Windows with scrcpy 5.0.1 and POCO Android 16. Linux and macOS still need device testing.
