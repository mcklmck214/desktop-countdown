# Desktop Countdown

[![Version](https://img.shields.io/github/v/release/mcklmck214/desktop-countdown?label=Version&color=blue)](https://github.com/mcklmck214/desktop-countdown/releases)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-lightgrey.svg)](#system-compatibility)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Bilibili](https://img.shields.io/badge/Bilibili-%E5%9B%9B%E5%A4%A9%E4%B8%8D%E6%99%9A-00A1D6.svg)](https://space.bilibili.com/2061499488)
[![Afdian](https://img.shields.io/badge/%E7%88%B1%E5%8F%91%E7%94%B5-%E8%B5%9E%E5%8A%A9%E4%BD%9C%E8%80%85-946CE6.svg)](https://ifdian.net/a/wmxgj)

**Languages:** [简体中文](README.md) | **English** | [日本語](README.ja.md)

A transparent countdown widget that stays in the corner of your desktop: a frameless little window that keeps an eye on multiple “days left” at once.

> Current version: **Beta 0.9**
>
> Product page: <https://mcklmck214.github.io/desktop-countdown/>

## Features

- **Two timing modes**
  - `n days later`: rolls over automatically every day, ideal for recurring goals such as “keep a streak”
  - `specific date`: counts down to a fixed date; expired items can be removed in one click
- **Automatic sorting**: items are sorted by remaining days in ascending order, expired ones sink to the bottom
- **Tiered colors**: today / within 3 days / within 7 days / within 30 days / within 365 days / within 1000 days, each with its own color, customizable
- **Frameless floating window**: translucent plate + system shadow + Windows 11 rounded corners; dark/light themes, draggable and lockable
- **System tray**: show/hide, lock, settings, guide, toolbox, about, export log
- **Right-click menu**: add, settings, lock and hide directly from the main window
- **Double-click to edit**: change name, time and color of an item
- **Portable mode**: place a `portable.txt` next to the executable and saves go to the program folder instead of your home directory
- **Toolbox**: launch `Plain Craft Launcher 2.exe` and `geek.exe` from the `toolbox/` folder (the latter auto-elevates via UAC)
- **Task rules**: run 7 actions while selected programs are running — hide / show / lock / unlock / move / fade / quit — with per-item targets and automatic restore
- **Top clock bar**: show/hide, separate font size and color; 5 lock-mark positions, lock fade and auto-delete after expiry
- **Dark / light themes**: rounded buttons, sliders, slide switches and segmented selectors, applied instantly
- **Tunable values**: common numbers live in `settings.ini`; restart the app after editing
- **Single instance**: a second launch shows a notice and exits, so two windows never fight over the same save file
- **HiDPI friendly**: DPI aware; window position is restored per monitor work area on multi-monitor setups

## Screenshots

### Main window

Six tiers of remaining days are color-coded automatically; items are sorted by days and expired ones sink to the bottom.

![Main window](docs/screenshots/i18n/en/main-window.png)

### Settings

Always on top, run at startup, portable mode, language, dark mode, top clock, lock mark, lock fade, auto-delete, text color and size, save location, toolbox, about, task settings.

![Settings](docs/screenshots/i18n/en/settings.png)

### Context menu

Left-click the tray icon to show/hide the main window; right-click opens the full menu.

![Context menu](docs/screenshots/i18n/en/tray-menu.png)

### Toolbox

Launch the download tool (Plain Craft Launcher 2) and the uninstall tool (Geek Uninstaller) in one click; both live in `toolbox/`, and the latter auto-elevates via UAC.

| Program | Version | Author | Notes | Homepage |
| --- | --- | --- | --- | --- |
| Plain Craft Launcher 2 (PCL2) | 2.99.0.1 | 龙腾猫跃 (LTCat) | Minecraft Java launcher, MIT open source, free | <https://github.com/Meloong-Git/PCL> |
| Geek Uninstaller | 1.5.3.170 | Thomas Koen | Lightweight uninstaller, free for personal use | <https://geekuninstaller.com> |

> Both are third-party programs and remain the property of their authors. The toolbox only provides shortcuts; you may replace or remove them.

![Toolbox](docs/screenshots/i18n/en/toolbox.png)

### About

Built-in changelog, author, Afdian support and feedback entry points.

![About](docs/screenshots/i18n/en/about.png)

### Languages

Chinese / English / Japanese are supported. Switch under “Settings → Language”; the change is fully applied after restarting the app.

### Linux

Ubuntu 24.04 (packaged build, six-tier colors / settings / about):

![Ubuntu](docs/screenshots/linux-ubuntu.png)

Kali Linux (packaged build, Xfce desktop, settings and about):

![Kali](docs/screenshots/linux-kali.png)

NOI Linux (Ubuntu 20.04 kernel; source run only with `python3 wmxgj_Beta0_9.py`):

![NOI Linux](docs/screenshots/linux-noi.png)

On Linux there is no `-transparentcolor` keying; the window is shown with a translucent dark plate. Packaged builds come in two variants: **full** bundles GTK tray dependencies and works via `libayatana-appindicator`; **lite** drops GTK and uses the XEmbed backend, which automatically switches a non-Latin tray title to English so the tray still starts, and falls back to keyboard shortcuts if the tray is unavailable; everything else keeps working. Running from source requires `pip install pystray pillow`; if missing, the app reports “system tray unavailable” and everything else works normally.

## System compatibility

| System | Status |
| --- | --- |
| Windows 11 | Verified; supports system rounded corners and DWM shadow |
| Windows 10 | Verified |
| Windows 8.1 | Verified |
| Windows 7 / Vista | Windows 7 verified with Beta 0.8 (Python 3.8 build, 64-bit); Vista untested |
| Kali Linux | Verified; both full and lite packaged builds run |
| Ubuntu 24.04 | Verified with the packaged build |
| NOI Linux (Ubuntu 20.04) | Source only: the packaged build needs a newer glibc, use `python3 wmxgj_Beta0_9.py` |

## Download

| Channel | Link | Code |
| --- | --- | --- |
| GitHub Releases (recommended) | <https://github.com/mcklmck214/desktop-countdown/releases> | none |
| Lanzou Cloud | <https://wwbjl.lanzout.com/b01i60gmid> | `stbw` |
| EdgeCOS | <https://user.edgecos.com/s/NCxRhxJx> | none |
| 123 Pan | <https://1845990486.share.123pan.cn/123pan/APOqTd-sZLFh> | none |
| Quark Pan | <https://pan.quark.cn/s/a979bc4c2900?pwd=nbM1> | `nbM1` |
| Baidu Pan | <https://pan.baidu.com/s/1vuZrvnPnc2VFf7GtPIIeGQ?pwd=stbw> | `stbw` |

### SHA256 verification

GitHub Releases also provides `SHA256SUMS.txt`. Put it next to the downloaded file and verify:

```powershell
# Windows PowerShell
Get-FileHash .\wmxgj_Beta0_9.exe -Algorithm SHA256
```

```bash
# Linux (same folder as SHA256SUMS.txt)
sha256sum -c SHA256SUMS.txt
```

Mirror sites may not include the checksum file; use the one from GitHub Releases as the reference.

## Run

```bash
pip install -r requirements.txt
python wmxgj_Beta0_9.py
```

- Requires `tkinter` (standard library), `pystray`, `Pillow` (tray icon; if missing, the app falls back to keyboard shortcuts)
- No taskbar icon appears after launch; everything starts from the **system tray**. If the tray is not visible, press `Ctrl+Shift+L` to toggle lock or `Ctrl+Shift+N` to add a countdown (both shortcuts are enabled automatically on Linux lite builds without a tray)
- On Linux, settings offers a "Linux simple mode": semi-transparent, or a solid plate (no transparency, for desktops without a compositor)
- Linux packaged builds: Releases provides **full** (with GTK tray dependencies) and **lite** (XEmbed tray, smaller); `chmod +x` and run directly (verified on Kali / Ubuntu 24.04)

## Project layout

```
wmxgj_Beta0_9.py  Main program: window, menus, tray, single instance, core logic
config.py         Shared constants: version, dark/light palettes, font detection, buttons, centering
ui_kit.py         Pure Canvas rounded widgets: buttons, sliders, switches, segmented selectors
dialogs.py        All Toplevel dialogs
i18n.py           Language manager
utils.py          Utilities: paths, dates, DPI, DWM shadow/rounded corners, multi-monitor work area, autostart, logging
storage.py        Config I/O: save location, atomic writes, portable mode, instance file lock
lang.json         UI translations (zh / en / ja)
settings.ini      Tunable values (font ranges, opacity, snap distance, task check interval, etc.)
pic/              Image assets (tray icon image.png)
song/             Music assets
html/             HTML assets
toolbox/          Toolbox programs (Plain Craft Launcher 2.exe, geek.exe)
requirements.txt  Runtime dependencies (pystray, Pillow)
OLD_FILES/        Historical sources and builds (archive only, not used at runtime)
```

## Save location

- Default: `%USERPROFILE%\.desktop_countdown.json` (config), `~/.desktop_countdown_dir.json` records a custom save directory
- Portable mode: when `portable.txt` exists next to the executable, the config is written to the program folder
- All writes use “temp file + atomic replace”, so an abnormal exit never corrupts the save

## Version history

| Version | Highlights |
| --- | --- |
| Beta 0.9 | Task rules (7 actions), top clock bar, lock mark positions, lock fade, auto-delete after expiry, window presets, dark/light themes, rounded controls, settings.ini, new log names, SHA256 checksums |
| Beta 0.8 | Fixed “n days later” countdown not decreasing, reset base date, export log, 10s process polling, Linux simple mode and shortcut fallback, font/DPI adaptation, modular split, cross-platform file lock, CI builds |
| Beta 0.7 | Multi-language UI (zh / en / ja), language switch in settings, expanded changelog, Linux tray title fallback |
| Beta 0.6 | Auto-hide by app list, list management in settings, Win7-compatible packaging |
| Beta 0.5 | GitHub link on the About page, Linux full/lite builds |
| Beta 0.4 | Right-click menu, auto sorting, split utils/storage, portable mode, DPI awareness, multi-monitor, DWM shadow and rounded corners, dark translucent plate |
| Beta 0.3 | Single instance, toolbox, dimmed lock, frozen-path support, atomic config writes |
| Beta 0.2.1 | System tray, double-click editing, tiered colors, RGB color picker, autostart, custom save location |
| Beta 0.1 / Alpha 0.0.1 | Initial release: transparent window, add/edit countdowns, tiered colors |

## Author

- Bilibili: <https://space.bilibili.com/2061499488>
- Email: <mcklmck214@outlook.com>
- Afdian: <https://ifdian.net/a/wmxgj>

## Feedback (QQ groups)

| Group | Number | Join link |
| --- | --- | --- |
| Feedback group | 823223052 | <https://qm.qq.com/q/livvSfQFfG> |
| Chat group | 684287871 | <https://qm.qq.com/q/1Q95hMYAxG> |

> Note: parts of this project were written with AI assistance.
