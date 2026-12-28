# Dock Station: Asus Eee PC (antiX) + POCO M8 Pro

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Languages:** [Русский](README.md) · [English](README.en.md)

Repository: https://github.com/TrueImmortal82/dock-station-.git

This project turns an **Asus Eee PC netbook + POCO Android phone** into a dock station:

- **phone = compute/brain** (Android apps, WebView shell, local menu HTTP server);
- **netbook = peripheral** (screen, keyboard, touchpad, power) + a thin antiX client (`scrcpy` + control bar).

antiX **remains a full OS**. Dock mode is a fullscreen `scrcpy` window on top of the normal antiX desktop — not a kiosk, not an OS replacement, and not a container.

## Screenshots

| Dock home screen | Dock home screen (compact recent apps) |
|---|---|
| ![Dock home screen](docs/screenshots/home-screen.png) | ![Compact recent apps](docs/screenshots/home-screen-compact.png) |

> Screenshots show the Android virtual display (Dock Menu WebView) on top and the antiX control bar at the bottom.

## Features

- **Horizontal Android mode on the netbook**: `scrcpy` creates an Android virtual display `1024x600/140` (landscape), without mirroring the phone's physical screen.
- **Dedicated phone-side menu shell**: `com.dockstation.menu` (WebView APK), no Chrome/address bar/tabs.
- **Home page**: clock, date, weather, and recent apps.
- **Recent apps**: apps launched from the menu are tracked on the phone and shown on Home.
- **App menu**: selected app tiles (catalog + selection in settings).
- **PC/Desktop mode (full Android app catalog)**: monitor icon in antiX bar opens a horizontal full catalog (all launchable apps from `apps.tsv`) inside Dock Menu.
- **Netbook controls (antiX bar)**: Back / Home / Apps / PC mode / Power, battery indicator, settings.
- **Quick settings**: Wi-Fi, brightness, volume, battery, app tile selection.
- **Input**: UHID keyboard (Cyrillic), SDK mouse; X11 layout `us,ru` (Ctrl+Shift), RU/EN indicator.
- **Auto start/connect**: `dock-loop.sh` waits for ADB device and starts/restarts the dock session.
- **Safe return**: unplugging USB exits `scrcpy` and returns to normal antiX desktop.

## Architecture (actual)

### Device roles

- **POCO/Android phone** runs apps and UI logic:
  - creates an Android virtual display;
  - runs the `com.dockstation.menu` WebView shell;
  - serves HTML/fonts/JSON locally via `toybox nc` on `127.0.0.1:8765`.
- **Asus Eee PC (antiX 32-bit)** displays and controls:
  - `scrcpy` renders the phone virtual display;
  - `dock_bar.py` draws the bottom control bar over `scrcpy`;
  - `dock_settings.py` provides the settings sidebar.

### Startup flow

1. antiX autostart: `~/.config/autostart/dock-station.desktop` -> `dock-loop.sh`.
2. `dock-loop.sh` waits for an `adb` device.
3. `start-dock.sh`:
   - applies Android/system settings (landscape/freeform etc.);
   - pushes `phone/` to `/sdcard/dock/`;
   - starts the phone-side HTTP server (`http_server.sh`);
   - starts `scrcpy` with a virtual display;
   - detects `display_id` and launches Dock Menu on that display;
   - starts `dock_bar.py`.
4. On USB disconnect, the session exits and antiX remains a normal desktop.

## UI modes

### 1. Home
- File: `phone/home.html`
- Shows clock/date/weather and recent apps.
- Recent apps are loaded from `/recent.json`.

### 2. Apps (selected tiles)
- Route `/` / `/apps` in `phone/handler.sh`.
- HTML is generated dynamically from `apps.tsv` + `apps_enabled`.

### 3. Desktop/PC mode (full app catalog)
- Route `/desktop` in `phone/handler.sh`.
- Generates a horizontal grid of **all apps** from `apps.tsv`.
- Opened by the monitor icon in the antiX bar (or `--es page desktop`).
- This is the safe PC mode for this device: native MIUI `SECONDARY_HOME` produced a black screen on the scrcpy virtual display, so a WebView catalog is used.

## Current project status

- App catalog refreshed from the phone (launchable apps, user 0) and stored in `phone/apps.tsv` (**61 apps**).
- Home screen updated: compact centered recent-apps block, no extra large PC-mode button.
- Video quality increased in `dock.conf`: `DOCK_BITRATE=5M` (h264, 30 fps, 1024x600/140). Reduce to `3M`/4M if Atom N270 struggles.
- `InstaPro` removed from the catalog (by request).

## Repository layout

| File/dir | Purpose |
|---|---|
| `dock.conf` | Virtual display/video parameters (`scrcpy`) |
| `start-dock.sh` | Dock session startup (ADB, push, scrcpy, WebView, bar) |
| `dock-loop.sh` | USB wait loop / auto-restart |
| `dock_bar.py` | antiX bottom control bar (Tk) |
| `dock_settings.py` | Settings sidebar (Wi-Fi/brightness/volume/battery/app selection) |
| `dock_icons.py` | Bar icons (Tk/PNG) |
| `dock_appicons.py` | App icons in settings |
| `dock_text.py` | Crisp text rendering for Tk/Canvas |
| `phone/http_server.sh` | Phone-side mini HTTP server (toybox nc) |
| `phone/handler.sh` | HTTP routing/page generation/launch/recent |
| `phone/head.html` | App catalog HTML/CSS/SVG icons |
| `phone/tail.html` | App tile click JS |
| `phone/home.html` | Home page (clock/weather/recent apps) |
| `phone/apps.tsv` | App catalog (`id|package|icon|name`) |
| `phone/apps_enabled` | Enabled tiles (phone copy) |
| `apps_selected` | Enabled tiles (netbook copy) |
| `phoneapp/` | Android WebView shell sources + `dock-menu.apk` |
| `INSTALL.md` / `INSTALL.en.md` | Setup guides |
| `PROJECT_HISTORY.md` | Development history / ideas vs implementation |

## Requirements (short)

### Netbook
- antiX Linux (tested on antiX 23/26, 32-bit)
- X11 (antiX IceWM/zzzfm environment)
- `scrcpy`, `adb`, `python3`, Tk

### Phone
- Android with USB debugging (ADB) enabled
- Debugging authorization for the PC
- `dock-menu.apk` installed (or auto-install via `start-dock.sh`)

## Quick start (manual)

> Full guide: [INSTALL.en.md](INSTALL.en.md)

1. Connect the phone via USB and confirm `adb devices` sees it.
2. Copy the project to the netbook (e.g. `/home/user/dock-station`).
3. Check `dock.conf` (resolution/bitrate).
4. Run:

```sh
cd /home/user/dock-station
./launch-dock.sh
```

## Important notes

- Uses an Android **virtual display** via `scrcpy` (`--new-display`), not physical screen mirroring.
- Dock Menu is force-stopped before launch on a new virtual display to avoid wrong WebView size/position.
- The menu HTTP server runs **on the phone** and listens on `127.0.0.1:8765`.
- PC mode uses a WebView catalog (`/desktop`), not native MIUI secondary launcher (black screen on this device/VD).

## Documentation

- Setup (RU): [INSTALL.md](INSTALL.md)
- Setup (EN): [INSTALL.en.md](INSTALL.en.md)
- Development history / ideas vs implementation: [PROJECT_HISTORY.md](PROJECT_HISTORY.md)

## License

MIT — see [LICENSE](LICENSE).
