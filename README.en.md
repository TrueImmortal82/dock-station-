# Dock Station

[Русский](README.md) · [Download for Windows x64](https://github.com/TrueImmortal82/dock-station-/releases/latest/download/Dock-Station-Windows-x64.zip) · [Releases](https://github.com/TrueImmortal82/dock-station-/releases)

**Run Android apps on your phone using your computer’s display, keyboard, mouse and speakers.** Connect over USB to open a dedicated Android virtual display. You can turn off the phone’s physical screen during a session.

![Home screen with clock, weather and recent apps](docs/screenshots/home-bricks.png)

## Get started on Windows

1. Extract the [Windows x64 archive](https://github.com/TrueImmortal82/dock-station-/releases/latest/download/Dock-Station-Windows-x64.zip). The executable includes the Python runtime.
2. Install [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) and [scrcpy](https://github.com/Genymobile/scrcpy/releases). Add both directories to PATH. Auto sizing was tested with scrcpy 5.0.1.
3. Enable USB debugging and authorize your computer. From the extracted directory, run `adb install -r phone/dock-menu.apk` unless this version of Dock Menu is already installed.
4. Open `dist/DockStation.exe`, select the phone and click **Запустить** (Start).

The Russian-language home screen shows the clock, weather and recent apps. Select **Все приложения** (All apps) to search the catalog. **Домой** (Home) brings you back. Navigation and volume controls stay below the Android display.

## Platforms

| Platform | Features |
| --- | --- |
| [Windows x64](PORTABLE.md#english) | Integrated Android display, audio and adaptive resolution. Tested on Windows 11 with a POCO phone running Android 16. |
| [antiX / X11](ANTIX.en.md) | Original netbook setup with a control bar, quick settings and automatic connection. [Setup guide](INSTALL.en.md). |
| [Linux and macOS](PORTABLE.md#english) | Separate Python and Tk controller with search, favorites and mirroring. Run `python3 dock_portable.py`. Device testing on these systems is still pending. |

**Авто** (Auto) resizes the virtual display with the Windows client. If an app clips its controls, stop the session and select **Планшет** (Tablet) or **Телефон** (Phone). Fixed-orientation apps may have side margins.

## Before you connect

- Audio forwarding covers device-wide output. Android and individual apps may restrict protected content, secondary displays or use while locked.
- Use a trusted computer. The tested POCO kept the virtual display accessible when locked. Click **Остановить** (Stop) before leaving your desk.
- Dock Menu runs on the phone using a local server at `127.0.0.1:8765`. The home screen uses ipwho.is for IP-based location and Open-Meteo for weather.

[Instructions and tests](PORTABLE.md) · [Project history](PROJECT_HISTORY.md) · [MIT license](LICENSE)
