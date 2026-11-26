# Dock Station installation and setup

**Languages:** [Русский](INSTALL.md) · [English](INSTALL.en.md)

Step-by-step guide for someone who just cloned this repository and wants the
same setup. For design decisions and the «idea → implementation» split, see
[`PROJECT_HISTORY.md`](PROJECT_HISTORY.md) (Russian). For the interface itself,
see [`README.md`](README.md) / [`README.en.md`](README.en.md).

## 0. Scope and tested hardware

antiX **stays a full OS**. Dock mode is a fullscreen `scrcpy` window over the
regular desktop plus a thin Tk bar at the bottom. It is not a kiosk, not
Alpine, not a replacement window manager and not a container.

| Component | Tested configuration |
| --- | --- |
| Netbook | Asus Eee PC, 1024×600, Atom N270, GMA 950 |
| OS | antiX 26.1 i686, X11 (IceWM), user `user` |
| Phone | POCO M8 Pro / HyperOS, Android 16 (SDK 36) |
| scrcpy | 3.3.4 from `trixie-backports` |
| Python | 3.13 + `tkinter` + `PIL` |
| Video | h264, 30 fps, 3 Mbit/s, virtual display `1024x600/140` |
| Android profile | primary, `--user 0` (not work profile 10) |

Do not push weaker CPUs above 30 fps. `dock.conf` has a fallback:
`DOCK_FPS=24`, `DOCK_BITRATE=2M`.

## 1. Packages on the netbook

Run as the normal desktop user, not root:

```sh
sudo apt update
sudo apt install -y \
  git adb scrcpy \
  python3-tk python3-pil fonts-ubuntu \
  x11-xkb-utils x11-xserver-utils xdotool scrot \
  alsa-utils iproute2 sudo
```

`scrcpy` must be at least 3.x: the flags `--new-display`,
`--display-ime-policy`, `--no-vd-destroy-content` and UHID keyboard were tested
on 3.3.4. If your repository has an older version:

```sh
echo 'deb http://deb.debian.org/debian trixie-backports main' | \
  sudo tee /etc/apt/sources.list.d/trixie-backports.list
sudo apt update
sudo apt -t trixie-backports install scrcpy
scrcpy --version
```

Grant the user access to brightness and USB:

```sh
sudo usermod -aG video,audio,plugdev "$USER"
```

Log out and back in so the new groups apply.

## 2. USB permissions (if `adb devices` sees nothing)

Find the Vendor ID:

```sh
lsusb
```

For Xiaomi/POCO it is usually `2717`. Add a rule:

```sh
sudo tee /etc/udev/rules.d/51-android.rules <<'EOF'
SUBSYSTEM=="usb", ATTR{idVendor}=="2717", GROUP="plugdev", MODE="0664"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Replug the cable and check:

```sh
adb devices
```

You want `xxxx  device`. If it says `unauthorized`, accept the USB debugging
prompt on the phone.

## 3. Phone setup

1. «About phone» → tap «Build number» 7 times → enable «Developer options».
2. Enable **USB debugging**.
3. On Xiaomi/HyperOS also enable **«Install via USB»**. On the first APK
   update, tick «Remember choice» → «Install».
4. Install Gboard with Russian and English. The Android physical keyboard
   layout («Android keyboard — scrcpy») must be Russian: it decides the
   characters produced by UHID input.
5. Use a data cable, not a charge-only cable.

Check:

```sh
adb shell getprop ro.build.version.release
adb shell getprop ro.build.version.sdk
adb shell cat /sdcard/dock/display_id 2>/dev/null || echo 'not yet'
```

## 4. Clone and place the files

The simplest path is the one used by the author:

```sh
git clone https://github.com/TrueImmortal82/dock-station-.git /home/user/dock-station
cd /home/user/dock-station
chmod +x ./*.sh ./phone/*.sh
```

If you clone elsewhere, replace `/home/user/dock-station` with your path in the
three `.desktop` files:

- `dock-station.desktop` — autostart the cable-wait loop;
- `ru-keyboard.desktop` — `us,ru` layout with Ctrl+Shift toggle;
- `desktop-icon.desktop` — the «Dock Station» desktop icon.

Install them:

```sh
mkdir -p ~/.config/autostart ~/Desktop
cp dock-station.desktop ru-keyboard.desktop ~/.config/autostart/
cp desktop-icon.desktop ~/Desktop/
```

Log out of the antiX session (or reboot) so autostart and the layout are picked up.

## 5. Configuration

Edit `dock.conf`:

```sh
DOCK_DISPLAY=1024x600/140   # virtual Android display resolution/DPI
DOCK_CODEC=h264             # Atom N270 cannot decode H.265/AV1
DOCK_FPS=30                 # cap: 30
DOCK_BITRATE=3M             # 2–3 Mbit/s is enough
DOCK_USER=0                 # primary Android profile
```

For another display matrix change only `DOCK_DISPLAY`; leave the rest alone.
Profile `10` is not supported: all `am start` calls use `--user 0`.

System locale is `ru_RU.UTF-8`. The GUI layout comes from
`set-ru-keyboard.sh`: `us,ru`, toggled with **Ctrl+Shift** (Alt is reserved as
MOD in scrcpy). The console stays `us` — normal.

The sidebar toggles Wi-Fi through `sudo ip link set wlan0 up/down`. To avoid a
password prompt, add a sudoers rule (replace `user` and the path to `ip` with
your own):

```sh
sudo visudo
# user ALL=(root) NOPASSWD: /usr/bin/ip link set wlan0 up, /usr/bin/ip link set wlan0 down
```

If your interface is not `wlan0`, fix it in `dock_settings.py`.

## 6. Menu shell (APK)

A signed `phone/dock-menu.apk` is included. `start-dock.sh` installs it on the
first run if `com.dockstation.menu` is missing.

Check manually:

```sh
adb shell pm list packages com.dockstation.menu
```

Rebuild only after editing `phoneapp/src/.../MainActivity.java`:

1. Open `phoneapp/build.ps1` in PowerShell and adjust `$sdk`, `$bt`, `$jar`,
   `$jdk`, `$proj` for your Android SDK 36 / build-tools 36.1.0 / JDK 21.
2. Run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\phoneapp\build.ps1
   ```

3. Copy the resulting `phoneapp/dock-menu.apk` into `phone/` as well: that is
   where `start-dock.sh` pushes from.

The keystore is not committed: the script creates it on first build. Use your
own passwords in `build.ps1` if you want your own key.

## 7. First run

Plug in the cable. After 8–10 s a fullscreen clock/weather page and the bottom
bar should appear. Or start manually:

```sh
cd /home/user/dock-station
./launch-dock.sh
```

`launch-dock.sh` only clears the stop flag; the real start is done by
`dock-loop.sh`, already running from autostart. Do not call `start-dock.sh`
manually in parallel — you would get two sessions.

State check:

```sh
R=/home/user/dock-station
echo "scrcpy=$(pgrep -xc scrcpy || true) bar=$(pgrep -fc 'dock_bar[.]py' || true) settings=$(pgrep -fc 'dock_settings[.]py' || true)"
echo "display_id=$(cat $R/.display_id)"
cat "$R/dock.log"
adb shell 'ls -l /sdcard/dock; echo ---; cat /sdcard/dock/requests.log'
```

Expected: `scrcpy=1`, `bar=1`, `settings=1`, non-zero `display_id`, and the
first requests in `requests.log` are `/home.html`, `/Ubuntu-R.ttf`,
`/favicon.ico`.

When starting over SSH, set the X environment:

```sh
export DISPLAY=:0.0 XAUTHORITY=/home/user/.Xauthority
```

## 8. What you see

- **Home page** opens on every start. City, coordinates and timezone come from
  `ipwho.is`, weather from Open-Meteo; clock and date use
  `Intl.DateTimeFormat` with that timezone. Without network, the last values
  from `localStorage` are shown.
- **Bottom bar**: «←» sends `keyevent 4`, Home shows the clock page, the grid
  shows the app page, Power closes the dock, the gear opens settings. No text
  labels. Both pages are one WebView inside `com.dockstation.menu` — no Chrome,
  address bar or tabs.
- **Settings**: brightness in 10% steps, volume in 5%, battery, Wi-Fi and tile
  picker. The sidebar runs in the background and opens in one frame. Wi-Fi
  only changes after confirmation because SSH may drop.
- **Power** removes the bar, sidebar and `scrcpy`, even if an old process
  survived. The dock will not restart while the cable is plugged; click the
  **Dock Station** desktop icon to start it again.
- **Unplugging** returns to normal antiX; replugging starts the dock again.
  The old WebView is force-stopped, so the page never shrinks into the top-left
  corner.

## 9. Custom app tiles

Catalog: `phone/apps.tsv`, format:

```text
id|package|-icon-legacy-|Display name
telegram|org.telegram.messenger|✈️|Telegram
```

The third field is legacy and unused: the real icon comes from
`<symbol id="i-ID">` in `phone/head.html` and from the `ICONS` dictionary in
`dock_appicons.py`. Add both entries for a new app; otherwise the sidebar
falls back to a generic file icon.

Selected tiles live in `apps_selected` (netbook) and
`/sdcard/dock/apps_enabled` (phone). Change them in the sidebar: the choice is
saved immediately and the menu reloads via `com.dockstation.menu.RELOAD`, no
F5. The repository may contain the original six-app baseline or an extended
selection — both are fine.

## 10. Updating

```sh
cd /home/user/dock-station
git pull
```

Then press Power in the bar, or set the stop flag before overwriting a running
shell script:

```sh
printf stopped > .dock_stop
pkill -x scrcpy
sleep 3
```

After updating files, click the **Dock Station** icon. `start-dock.sh` pushes
`phone/` to the device on every start; Python and `.sh` edits need a session
restart.

Before committing:

```sh
sh -n ./*.sh
python3 -m py_compile ./*.py
git status --short
```

## 11. Troubleshooting

| Symptom | What to check |
| --- | --- |
| `adb devices` empty / `unauthorized` | USB debugging, phone prompt, udev rule, data cable |
| Dock does not start | `cat dock.log`, `adb get-state`, `scrcpy --version`, `.dock_stop` flag |
| Black screen instead of menu | `adb shell pm list packages com.dockstation.menu`, `scrcpy.log`, h264 codec |
| Page shrinks to top-left after USB | `start-dock.sh` must run `adb shell am force-stop com.dockstation.menu` before `am start` |
| Exit leaves the bar behind | cleanup must use `pkill -f '[d]ock_bar[.]py'`, not `kill "$BAR_PID"`; stale `.settings_cmd` is removed at bar start |
| Sidebar does not open | `pgrep -af dock_settings`, `.settings_lock`, `.settings_cmd`; remove the stale flag and restart |
| Apps page stalls | server must be `nc -L`; `.apps.html` generated via `$$` temp file + `mv` |
| Russian input fails | Gboard layout, `selected_input_method_subtype`, `--keyboard=uhid`, `input -d <display>`; the X layout is unrelated |
| No city/weather | phone needs internet for `ipwho.is` and Open-Meteo; test with `curl` inside `adb shell`; otherwise cache is used |
| Brightness does not change | user in group `video`, path `/sys/class/backlight/intel_backlight/brightness` |
| Wi-Fi does not switch | sudo rule for `ip link set wlan0 up/down`; interface name may differ |

Never use `pkill -f 'scrcpy --new-display'`: the pattern matches the SSH call
itself and kills your shell. Safe forms:

```sh
pkill -x scrcpy
pkill -f '[d]ock-loop[.]sh'
pkill -f '[d]ock_bar[.]py'
pkill -f '[d]ock_settings[.]py'
```

## 12. Before publishing on git

`.gitignore` excludes runtime flags, logs, `__pycache__`, build artifacts and
the keystore. Make sure you are not committing:

- `.dock_stop`, `.display_id`, `.user_id`, `.clock_mode`, `.clock_lang`;
- `dock.log`, `scrcpy.log`, `/sdcard/dock/requests.log`;
- `phoneapp/build/`, `*.idsig`, `*.keystore`, `__pycache__/`;
- personal screenshots and APKs you do not want to share.

The project is licensed under MIT — see [`LICENSE`](LICENSE). No API keys are
needed: both weather services are public.
