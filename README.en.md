# Dock Station: Asus Eee PC (antiX) + POCO M8 Pro

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Languages:** [Русский](README.md) · [English](README.en.md)

Repository: https://github.com/TrueImmortal82/dock-station-.git

antiX **remains a full operating system**. Dock mode is just a fullscreen
`scrcpy` window on top of the normal antiX desktop — not a kiosk, not a
replacement distribution, not a container.

Step-by-step setup: [English](INSTALL.en.md) ·
[Русский](INSTALL.md) ·
[Full development history](PROJECT_HISTORY.md) (Russian, with idea/implementation split).

## How it works

1. At antiX login, `~/.config/autostart/dock-station.desktop` starts
   `dock-loop.sh`, which waits for the phone over `adb`.
2. When the cable is connected, `scrcpy` creates an Android virtual display
   `1024x600/140` in landscape. The physical phone screen is never mirrored:
   with a PIN lock, Android blocks Back/Home and input on the mirror.
3. A dedicated `com.dockstation.menu` app runs inside that display: a fullscreen
   WebView, no Chrome, address bar or tabs. It shows the app grid — Telegram,
   YouTube, Instapro, Clock, CX File Explorer and Gmail. The page and its mini
   HTTP server live **on the phone** (`/sdcard/dock/`, toybox `nc`), so the
   shell opens `http://127.0.0.1:8765/` itself. `scrcpy-server` supplies video,
   sound and input to the netbook.
4. antiX draws a thin bottom bar over the `scrcpy` window: clock/calendar with
   a language pill on the left, four icon-only buttons (Back / Home / Apps /
   Power) in the centre, settings gear and battery on the right.
5. Unplugging the cable exits `scrcpy` and returns you to the normal antiX
   desktop. On reconnect, the dock starts again. The old WebView is bound to
   the previous virtual display, so `am force-stop` is called before launching
   on the new display — otherwise the page collapses into the top-left corner.

## Components

| File | Purpose |
| --- | --- |
| `dock.conf` | virtual display resolution/DPI, codec/FPS/bitrate |
| `start-dock.sh` | starts `scrcpy`, the phone-side server and the control bar |
| `dock-loop.sh` | waits for the phone and restarts the dock |
| `phone/http_server.sh`, `phone/handler.sh` | HTTP server running on Android |
| `phone/head.html`, `phone/tail.html` | page shell for the app grid |
| `phone/home.html` | start page ("Home") with pixel clock and weather |
| `phoneapp/` | source and signed `dock-menu.apk` WebView shell |
| `phone/apps.tsv` | app catalog: id, package, legacy icon, name |
| `phone/apps_enabled`, `apps_selected` | selected tiles on phone / netbook copy |
| `dock_bar.py` | bottom Tk bar above `scrcpy` |
| `dock_settings.py` | Wi-Fi, brightness, volume, battery, tile picker |
| `dock_icons.py` | antialiased Tk icons (4× render, LANCZOS downscale) |
| `dock_appicons.py` | vector app icons and checkmarks for the sidebar |
| `dock_text.py` | crisp Canvas text via FreeType instead of fractional Tk scaling |
| `dock.Xresources` | ClearType-like Xft antialiasing |
| `phone/Ubuntu-R.ttf` | sans-serif font for the phone page |
| `toggle-dock.sh` | manual dock on/off |
| `dock-station.desktop` | antiX autostart entry |
| `desktop-icon.desktop`, `launch-dock.sh` | desktop icon and safe restart |
| `INSTALL.md`, `.gitignore` | setup guide and git hygiene |
| `LICENSE` | MIT license |

## Clock in the bottom bar

The left segment is a clock. Click it for a popup calendar with month arrows
and today highlighted; `Esc` or an outside click closes it. The three-dot
button cycles four modes: time, date, current week and `DD.MM.YYYY`. The
`RU/EN` pill switches the **Android input language** through
`selected_input_method_subtype`; bar labels follow it. The new language applies
immediately, even in an already focused field: `ghbdtn` becomes «привет» without
refocusing. Changing the language in Android settings is picked up within a few
seconds. The mode is stored in `.clock_mode`, the language in `.clock_lang`.

## Appearance

The whole UI uses the sans-serif **Ubuntu** font. Xft antialiasing and
subpixel filtering are enabled through `dock.Xresources` at dock start, so text
looks like ClearType. Icons are rendered at 4× and downscaled with LANCZOS;
app tiles use embedded SVG icons instead of emoji, so diagonals stay crisp.

On startup, `start-dock.sh` opens the **home page** immediately:
`com.dockstation.menu/.MainActivity --es page home` — not the app grid and not
Chrome.

`home.html` shows a pixel-style clock and weather. Press Start 2P is embedded
as base64, weather icons are drawn pixel by pixel on a 16×16 canvas. City,
coordinates and timezone come from `ipwho.is` on every launch/refresh;
temperature comes from Open-Meteo with `timezone=auto`. Clock and date are
rendered with `Intl.DateTimeFormat` using that timezone, so they follow the
network automatically. Last values are cached in `localStorage` as a fallback.

## Controls

- **Plug in the cable** — the dock starts by itself. If it was closed with the
  Power button, click the **Dock Station** icon on the antiX desktop: it clears
  `.dock_stop` and `dock-loop.sh` picks it up in ~2 s.
- **Bottom bar**: «←» sends `keyevent 4`, Home shows the clock page, the grid
  shows the app page. Both pages live in the same WebView — no Chrome, no tabs.
  Clicking the already-active page does not reload it, so the response is
  instant. The phone server uses `nc -L`; a plain `nc -l` loop lost every third
  WebView request and the Apps page sometimes stalled. Power closes the bar,
  sidebar and `scrcpy`, even if a process from an older session survived. The
  gear opens settings.
- **Settings**: the gear slides out a right sidebar; close with `×` or `Esc`.
  It runs as a resident process (`--resident`) and appears in one frame.
  Brightness steps by 10%, volume by 5%, with round `−/+` buttons and a level
  bar. Battery and Wi-Fi are below; Wi-Fi changes require a «Yes» confirmation
  because SSH may drop.
- **App selection**: the app row opens a sidebar page with installed apps and
  vector icons. Tapping toggles a tile, saves it on the phone immediately and
  reloads the menu via `com.dockstation.menu.RELOAD` — on both add and remove,
  no F5, no focus steal. Scroll with the wheel. A copy lives in
  `apps_selected`. The original curated baseline was six apps; the bundled
  selection may currently include Office as a seventh tile.
- **Exit to antiX** — the Power button creates `.dock_stop`, so the dock will
  not restart while the cable stays plugged. Unplug/replug or use the desktop
  icon to bring it back.

## scrcpy flags

```
--new-display=1024x600/140   virtual display matching the netbook matrix
--video-codec=h264           Atom N270 cannot decode H.265/AV1
--max-fps=30 --video-bit-rate=3M
--keyboard=uhid              Android receives netbook keystrokes (Russian input)
--mouse=sdk                  stable cursor; UHID mouse was unreliable on HyperOS
--display-ime-policy=hide    no on-screen keyboard on the dock display
--no-vd-destroy-content      windows are not destroyed when the cable is pulled
--fullscreen --turn-screen-off
```

Tested with `scrcpy 3.3.4` from `trixie-backports`. The physical keyboard layout
in Android is «Russian - Android Keyboard - scrcpy», kept between restarts;
`ghbdtn` gives «привет». Hardware decoding is not needed on GMA 950.

## Language and keyboard

- System locale is `ru_RU.UTF-8`.
- GUI layout is `us,ru` toggled with **Ctrl+Shift** (Alt is reserved as MOD in
  scrcpy). Installed by `set-ru-keyboard.sh` via
  `~/.config/autostart/ru-keyboard.desktop`. The console stays `us`.
- The X layout only affects antiX. UHID sends scan codes; the active Gboard
  subtype decides the characters. The `RU/EN` pill changes
  `selected_input_method_subtype`. Verified: RU `ghbdtn` → «привет», EN keeps
  `ghbdtn`. `KeyCharacterMapFile` stays `Generic.kcm` — normal, switching goes
  through the IME.

## Tuning

- Slow? Set `DOCK_FPS=24`, `DOCK_BITRATE=2M` in `dock.conf`.
- ALSA `underrun occurred` → add `--no-audio` to `start-dock.sh` if sound is
  not needed.
- Only the primary Android profile is supported (`DOCK_USER=0`). User `10`
  was removed; all `am start` calls use `--user 0`.
- The old netbook-side server and static `phone/index.html` (Fossify tile)
  were removed; the page is served by the phone.
- Physical-screen mirroring (`--display-id=0`) was tested and reverted: with a
  PIN lock Android blocks Back, Home and clicks.
- Brightness writes directly to
  `/sys/class/backlight/intel_backlight/brightness`; the user is in group
  `video`, so no password prompt.
- The shell is built from `phoneapp/` (`build.ps1`, Android SDK 36 + JDK 21).
  A signed APK is included in `phoneapp/` and `phone/`; `start-dock.sh`
  installs it on first run. On HyperOS, confirm «Install via USB» once with
  «Remember choice».

## Caution with `pkill -f`

`pkill -f 'scrcpy --new-display'` also matches the SSH call itself and kills
your own shell. Use `pkill -x scrcpy` or the bracket trick:
`pkill -f 'start-[d]ock.sh'`.

## License

MIT, see [`LICENSE`](LICENSE). Author: TrueImmortal82.
