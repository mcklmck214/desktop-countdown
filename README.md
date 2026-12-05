# 无名小工具（Desktop Countdown）

[![Version](https://img.shields.io/github/v/release/mcklmck214/desktop-countdown?label=Version&color=blue)](https://github.com/mcklmck214/desktop-countdown/releases)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-lightgrey.svg)](#系统兼容性)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Bilibili](https://img.shields.io/badge/Bilibili-%E5%9B%9B%E5%A4%A9%E4%B8%8D%E6%99%9A-00A1D6.svg)](https://space.bilibili.com/2061499488)
[![爱发电](https://img.shields.io/badge/%E7%88%B1%E5%8F%91%E7%94%B5-%E8%B5%9E%E5%8A%A9%E4%BD%9C%E8%80%85-946CE6.svg)](https://ifdian.net/a/wmxgj)

一个常驻桌面角落的透明倒计时小工具：一个无边框小窗，同时盯住多个「还有多少天」。

**语言：** **简体中文** | [English](README.en.md) | [日本語](README.ja.md)

> 当前版本：**Beta 0.9**
>
> 产品介绍页：<https://mcklmck214.github.io/desktop-countdown/>

## 功能

- **两种计时方式**
  - `n 天后`：每天自动顺延，适合「连续打卡」这类滚动目标
  - `指定日期`：固定倒数到某一天，过期后可一键删除
- **自动排序**：条目按剩余天数升序排列，已过期的沉到底部
- **分档计时色**：今天 / 3 天内 / 7 天内 / 30 天内 / 365 天内 / 1000 天内各用一种颜色，支持自定义
- **无边框悬浮窗**：半透明底板 + 系统阴影 + Windows 11 圆角，支持深色 / 浅色主题，可拖动、可锁定
- **系统托盘**：隐藏 / 显示、锁定、设置、使用引导、工具箱、关于、导出日志
- **右键菜单**：主页右键即可新增、设置、锁定、隐藏
- **双击编辑**：双击条目修改名称、时间、颜色
- **便携模式**：程序目录放一个 `portable.txt`，存档就写到程序目录，不碰用户主目录
- **工具箱**：一键启动 `toolbox/` 目录下的 `Plain Craft Launcher 2.exe` 与 `geek.exe`（后者自动提权）
- **任务设置**：指定程序运行时执行隐藏、显示、锁定、解锁、移动、虚化、退出 7 种动作，可勾选作用条目，程序退出后自动还原
- **顶部时间栏**：显示 / 隐藏、独立字号与颜色；锁标 5 个位置、锁定虚化、到期自动删除
- **深色 / 浅色主题**：圆角按钮、滑动条、滑动开关与分段选择，切换即时生效
- **可调数值**：常用数值集中在 `settings.ini`，修改后重启程序生效
- **单实例检测**：重复启动会提示并退出，不会出现两个窗口抢同一个存档
- **高分屏友好**：开启 DPI 感知，多显示器按各自工作区还原窗口位置

## 界面

### 主界面

六档剩余天数自动配色，条目按天数升序排列，过期条目沉到底部。

![主界面](docs/screenshots/main-window.png)

### 设置窗口

最顶置、开机自启动、便携模式、语言、深色模式、顶部时间、锁标位置、锁定虚化、到期自动删除、文字颜色与大小、存档位置、工具箱、关于、任务设置。

![设置窗口](docs/screenshots/settings.png)

### 托盘菜单

左键托盘图标显示 / 隐藏主界面，右键打开完整菜单。

![托盘菜单](docs/screenshots/tray-menu.png)

### 工具箱

一键启动下载工具（Plain Craft Launcher 2）与卸载工具（Geek Uninstaller），两者放在 `toolbox/` 目录，后者自动 UAC 提权。

| 程序 | 版本 | 作者 | 说明 | 主页 |
| --- | --- | --- | --- | --- |
| Plain Craft Launcher 2（PCL2） | 2.99.0.1 | 龙腾猫跃（LTCat） | Minecraft Java 版启动器，MIT 开源、免费 | <https://github.com/Meloong-Git/PCL> |
| Geek Uninstaller | 1.5.3.170 | Thomas Koen | 轻量卸载工具，个人使用免费 | <https://geekuninstaller.com> |

> 以上为第三方软件，版权归原作者所有；工具箱仅提供快捷启动，可自行替换或删除。

![工具箱](docs/screenshots/toolbox.png)

### 关于

内置更新日志、作者、爱发电赞助与反馈入口。

![关于](docs/screenshots/about.png)

### 多语言界面

支持中文 / English / 日本語，可在「设置 → 语言」中切换，重启程序后完全生效。

<details>
<summary>English</summary>

| 主界面 | 托盘菜单 | 工具箱 |
|---|---|---|
| ![Main](docs/screenshots/i18n/en/main-window.png) | ![Menu](docs/screenshots/i18n/en/tray-menu.png) | ![Toolbox](docs/screenshots/i18n/en/toolbox.png) |

| 设置 | 关于 |
|---|---|
| ![Settings](docs/screenshots/i18n/en/settings.png) | ![About](docs/screenshots/i18n/en/about.png) |

</details>

<details>
<summary>日本語</summary>

| メイン画面 | 右クリックメニュー | ツールボックス |
|---|---|---|
| ![メイン](docs/screenshots/i18n/ja/main-window.png) | ![メニュー](docs/screenshots/i18n/ja/tray-menu.png) | ![ツール](docs/screenshots/i18n/ja/toolbox.png) |

| 設定 | このアプリについて |
|---|---|
| ![設定](docs/screenshots/i18n/ja/settings.png) | ![このアプリについて](docs/screenshots/i18n/ja/about.png) |

</details>

### Linux

Ubuntu 24.04（打包版，主界面六档配色 / 设置 / 关于）：

![Ubuntu](docs/screenshots/linux-ubuntu.png)

Kali Linux（打包版，Xfce 桌面，设置与关于窗口）：

![Kali](docs/screenshots/linux-kali.png)

NOI Linux（Ubuntu 20.04 内核，只能用 `python3 wmxgj_Beta0_9.py` 源码运行）：

![NOI Linux](docs/screenshots/linux-noi.png)

Linux 下没有 `-transparentcolor` 抠底，窗口以半透明深色底板呈现。打包版分两种：**full** 内置 GTK 托盘依赖，托盘经 `libayatana-appindicator` 正常工作；**lite** 剔除 GTK，托盘改走 XEmbed 后端，非拉丁托盘标题会自动改用英文名以保证托盘启动，若托盘仍不可用则降级为快捷键操作，其余功能不受影响。源码运行需自行 `pip install pystray pillow`，缺失会提示「无法启用系统托盘」，其余功能正常。

## 系统兼容性

| 系统 | 状态 |
| --- | --- |
| Windows 11 | 已验证，支持系统圆角与 DWM 阴影 |
| Windows 10 | 已验证 |
| Windows 8.1 | 已验证 |
| Windows 7 / Vista | Windows 7 已验证（Beta 0.8，Python 3.8 打包，64 位）；Vista 未测试 |
| Kali Linux | 已验证，打包版 full / lite 均可运行 |
| Ubuntu 24.04 | 已验证，使用打包版 |
| NOI Linux（Ubuntu 20.04） | 仅源码运行：打包版依赖较新的 glibc，请用 `python3 wmxgj_Beta0_9.py` |

## 下载

| 渠道 | 链接 | 提取码 |
| --- | --- | --- |
| GitHub Releases（推荐） | <https://github.com/mcklmck214/desktop-countdown/releases> | 无需 |
| 蓝奏云 | <https://wwbjl.lanzout.com/b01i60gmid> | `stbw` |
| EdgeCOS 边缘云 | <https://user.edgecos.com/s/NCxRhxJx> | 无需 |
| 123 云盘 | <https://1845990486.share.123pan.cn/123pan/APOqTd-sZLFh> | 无需 |
| 夸克网盘 | <https://pan.quark.cn/s/a979bc4c2900?pwd=nbM1> | `nbM1` |
| 百度网盘 | <https://pan.baidu.com/s/1vuZrvnPnc2VFf7GtPIIeGQ?pwd=stbw> | `stbw` |

### SHA256 校验

GitHub Releases 同时提供 `SHA256SUMS.txt`，下载后可与安装包放在同一目录进行校验：

```powershell
# Windows PowerShell
Get-FileHash .\wmxgj_Beta0_9.exe -Algorithm SHA256
```

```bash
# Linux（与 SHA256SUMS.txt 同目录）
sha256sum -c SHA256SUMS.txt
```

网盘渠道可能不附带校验文件，以 GitHub Releases 的 `SHA256SUMS.txt` 为准。

## 运行

```bash
pip install -r requirements.txt
python wmxgj_Beta0_9.py
```

- 依赖 `tkinter`（标准库）、`pystray`、`Pillow`（托盘图标；缺失时自动降级为快捷键操作）
- 启动后不会出现任务栏图标，一切从**系统托盘**开始；托盘不可见时按 `Ctrl+Shift+L` 切换锁定、`Ctrl+Shift+N` 新增倒计时（Linux lite 版托盘不可用时会自动启用这两个快捷键）
- Linux 下可在设置中切换“Linux 极简模式”：半透明，或纯色底板（不使用透明，适合无合成器的桌面）
- Linux 打包版：Releases 提供 **full**（含 GTK 托盘依赖）与 **lite**（XEmbed 托盘，体积更小）两种，`chmod +x` 后直接运行（Kali / Ubuntu 24.04 已验证）

## 文件结构

```
wmxgj_Beta0_9.py  主程序：窗口、菜单、托盘、单实例、核心业务
config.py         共享常量：版本、深色/浅色配色、字体探测、圆角按钮与居中
ui_kit.py         纯 Canvas 圆角控件：按钮、滑动条、滑动开关、分段选择
dialogs.py        全部 Toplevel 弹窗
i18n.py           多语言管理
utils.py          通用工具：路径、日期、DPI、DWM 阴影/圆角、多屏工作区、开机自启、日志
storage.py        配置读写：存档路径、原子写入、便携模式、单实例文件锁
lang.json         界面翻译（zh / en / ja）
settings.ini      可修改数值（字号范围、透明度、吸附距离、任务检查间隔等）
pic/              图片资源（托盘图标 image.png）
song/             音乐资源
html/             HTML 资源
toolbox/          工具箱程序（Plain Craft Launcher 2.exe、geek.exe）
requirements.txt  运行依赖（pystray、Pillow）
OLD_FILES/        历史版本源码与打包产物（仅存档，不参与运行）
```

## 存档位置

- 默认：`%USERPROFILE%\.desktop_countdown.json`（配置文件），`~/.desktop_countdown_dir.json` 记录自定义存档目录
- 便携模式：程序目录下存在 `portable.txt` 时，配置写到程序目录
- 所有写入使用「临时文件 + 原子替换」，异常退出不会损坏存档

## 版本记录

| 版本 | 主要内容 |
| --- | --- |
| Beta 0.9 | 任务设置（7 种动作）、顶部时间栏、锁标位置、锁定虚化、到期自动删除、快捷窗口位置、深色/浅色主题、圆角控件、settings.ini、日志改名与 SHA256 校验 |
| Beta 0.8 | 修复「n 天后」倒计时不减与重置基准日、导出日志、进程检测降频、Linux 极简模式与快捷键降级、字体/DPI 适配、模块化拆分、跨平台文件锁、CI 自动构建 |
| Beta 0.7 | 多语言界面（中/英/日）、设置内语言切换、更新日志扩充、Linux 托盘标题降级 |
| Beta 0.6 | 按应用名单自动隐藏、设置页名单管理、Win7 兼容打包 |
| Beta 0.5 | 关于页 GitHub 链接、Linux full/lite 打包 |
| Beta 0.4 | 右键菜单、自动排序、拆出 utils/storage、便携模式、DPI 感知、多显示器、DWM 阴影与圆角、深色半透明底板 |
| Beta 0.3 | 单实例检测、工具箱、锁定变淡、打包路径适配、配置原子写入 |
| Beta 0.2.1 | 系统托盘、双击编辑、分档计时色、RGB 选色、开机自启、存档位置自定义 |
| Beta 0.1 / Alpha 0.0.1 | 初版：透明窗口、新增/编辑倒计时、分档颜色 |

## 作者

- B 站：<https://space.bilibili.com/2061499488>
- 邮箱：<mcklmck214@outlook.com>
- 爱发电：<https://ifdian.net/a/wmxgj>

## 反馈与交流（QQ 群）

| 群 | 群号 | 加群链接 |
| --- | --- | --- |
| 无名小工具反馈群 | 823223052 | <https://qm.qq.com/q/livvSfQFfG> |
| 无名小工具交流群 | 684287871 | <https://qm.qq.com/q/1Q95hMYAxG> |

> 注：本程序部分为 AI 辅助编写。
