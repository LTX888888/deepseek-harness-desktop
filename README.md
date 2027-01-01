<div align="center">

<img src="assets/icon.png" width="96" alt="DeepSeek Harness Desktop icon">

# DeepSeek Harness Desktop for Linux

A native Linux desktop shell for the DeepSeek Harness AI agent.
GTK3 + WebKit2GTK window, official engine untouched, data stays on your machine.

[![Platform](https://img.shields.io/badge/platform-Linux-blue)](#requirements)
[![GTK](https://img.shields.io/badge/GTK-3.0-green)](#requirements)
[![WebKit](https://img.shields.io/badge/WebKit2GTK-4.1-green)](#requirements)
[![License](https://img.shields.io/badge/license-MIT-yellow)](LICENSE)

[English](#english) | [中文说明](#中文说明)

<img src="assets/screenshot.png" width="900" alt="DeepSeek Harness official interface running in the native Linux window">

</div>

---

## English

### What is this

DeepSeek Harness ships a local web UI (`dsh web`). This project wraps that
local service in a real native Linux window instead of a browser tab:
native header bar, back / forward / reload, zoom shortcuts, tray icon,
persistent cookies and window geometry. The official engine and its files
are not modified.

### Features

- Native GTK3 window with header bar and menu, no browser chrome
- WebKit2GTK rendering, persistent login cookies across restarts
- Local service pages (including login redirects) stay in the window;
  external links open in your system browser
- Window size and position remembered
- Tray icon toggles window visibility (Xfce and compatible panels)
- Keyboard shortcuts: Ctrl+R reload, Ctrl+Q quit, Ctrl+plus / Ctrl+minus zoom
- One-command installer: dependencies, systemd user service, desktop icon
- Binds to 127.0.0.1 by default; host and port are configurable
- The shell always opens http://127.0.0.1:3080, because official account
  login only accepts callbacks on a loopback address with a port

### Requirements

- Linux with GTK3 and WebKit2GTK 4.1 (Debian/Ubuntu, Fedora, Arch supported by the installer)
- Python 3 with GI bindings (`python3-gi` on Debian/Ubuntu)
- The official DeepSeek Harness engine, with `dsh` on your PATH
  (see https://github.com/deepseek-ai/deepseek-harness)
- A systemd user session for the background service (optional but recommended)

### Install

```bash
git clone https://github.com/LTX888888/deepseek-harness-desktop.git
cd deepseek-harness-desktop
./install.sh
```

That is all. The installer checks and installs GTK/WebKit dependencies,
locates the `dsh` engine, writes the `dsh-web` systemd user service,
installs the shell to `~/.local/share/deepseek-harness-desktop`, and
creates a desktop icon. Then launch **DeepSeek Harness** from your
desktop or application menu, or run:

```bash
deepseek-harness-desktop
```

Custom host or port:

```bash
./install.sh --host 127.0.0.1 --port 3080
```

`--host` is the address the engine binds. Even when you bind a LAN or
Tailscale address, the desktop shell still opens http://127.0.0.1:3080
on this machine, and the installer adds a small loopback proxy
(`dsh-loopback.socket`) forwarding 127.0.0.1 to the bind address.
This matters for login: the official account login only accepts
callbacks on `localhost`, `127.0.0.1` or `[::1]` with a port, so
opening the UI through a Tailscale or LAN address makes
"More -> Login" fail. Always sign in from the desktop shell (or
http://127.0.0.1:3080 in a local browser).

### Usage

| Action | How |
| --- | --- |
| Reload | Ctrl+R or the reload button |
| Quit | Ctrl+Q |
| Zoom in / out | Ctrl+plus / Ctrl+minus, or the header menu |
| Open current page in browser | Header menu, "在浏览器中打开" |
| Show / hide window | Click the tray icon |
| Service status | `systemctl --user status dsh-web` |
| Service logs | `journalctl --user -u dsh-web -f` |

Configuration via environment variables: `DSH_HOST`, `DSH_PORT`, `DSH_ICON`.

### How it works

```
+-----------------------------+        http://127.0.0.1:3080
|  GTK3 + WebKit2GTK shell    |  ---------------------------->
|  (this project, Python)     |        dsh web service
|  header bar, tray, cookies  |        (official engine,
+-----------------------------+         systemd user service)
```

The shell starts the `dsh-web` user service, reads the local URL
(including its access token) from the service journal, and loads it in
the window. Navigation policy keeps local pages in-window and sends
external links to the system browser. The service is started with
`--trusted-host 127.0.0.1:3080 --trusted-host localhost:3080` (plus
the bind address when it is not loopback). When the engine binds a
specific non-loopback address, a `dsh-loopback.socket` /
`dsh-loopback.service` pair (`systemd-socket-proxyd`) forwards
127.0.0.1:3080 to that address so the loopback login callback still
lands on this machine.

### FAQ

**The window is blank.** Check the service: `systemctl --user status dsh-web`.
If it is not running, start it with `systemctl --user start dsh-web`.

**Port 3080 is taken.** Re-run `./install.sh --port 3081`.

**I want it reachable from other devices.** Re-run with
`./install.sh --host 0.0.0.0` only on a trusted network, or bind to your
VPN/Tailscale address. The default 127.0.0.1 is local-only. Note that
official account login still has to happen through the loopback
address on this machine; it will fail from the Tailscale/LAN address.

**"More -> Login" fails.** You are probably opening the UI through a
non-loopback address. Official login only accepts callbacks on
`localhost` / `127.0.0.1` / `[::1]` with a port. Use the desktop
shell, which always opens http://127.0.0.1:3080, and make sure
`dsh-loopback.socket` is enabled if the engine binds a Tailscale or
LAN address (`systemctl --user status dsh-loopback.socket`).

**Where is my data?** Engine data lives in your DeepSeek Harness
workspace; shell state (window geometry, cookies) lives in
`~/.local/share/dsh-app`. Nothing is uploaded by this shell.

### Uninstall

```bash
systemctl --user disable --now dsh-web dsh-loopback.socket
rm -rf ~/.local/share/deepseek-harness-desktop ~/.local/bin/deepseek-harness-desktop
rm -f ~/.config/systemd/user/dsh-web.service \
      ~/.config/systemd/user/dsh-loopback.socket \
      ~/.config/systemd/user/dsh-loopback.service \
      ~/.local/share/applications/deepseek-harness-desktop.desktop \
      ~/Desktop/DeepSeek-Harness.desktop
systemctl --user daemon-reload
```

### License

MIT. See [LICENSE](LICENSE). DeepSeek Harness itself is a separate
project by DeepSeek; this shell is an independent community wrapper and
is not affiliated with DeepSeek.

---

## 中文说明

### 这是什么

DeepSeek Harness 官方提供本地 Web 界面（`dsh web`）。本项目把这个本地
服务装进一个真正的 Linux 原生窗口，而不是浏览器标签页：原生标题栏、
前进/后退/刷新、缩放快捷键、托盘图标、登录状态和窗口位置记忆。
官方引擎和文件不做任何修改。

### 特性

- GTK3 原生窗口和菜单，无浏览器边框
- WebKit2GTK 渲染，登录 Cookie 持久化，重启不掉线
- 本地页面（含登录跳转）留在窗口内，外链用系统浏览器打开
- 窗口大小和位置自动记忆
- 托盘图标点击显示/隐藏窗口（Xfce 等面板）
- 快捷键：Ctrl+R 刷新、Ctrl+Q 退出、Ctrl+加号/减号缩放
- 一条命令安装：依赖检查、systemd 用户服务、桌面图标全自动
- 默认只监听 127.0.0.1，地址和端口可配置
- 壳固定打开 http://127.0.0.1:3080，因为官方账号登录只认带端口的
  本机回环地址回调

### 环境要求

- Linux，GTK3 + WebKit2GTK 4.1（安装脚本支持 Debian/Ubuntu、Fedora、Arch）
- Python 3 及 GI 绑定（Debian/Ubuntu 包名 `python3-gi`）
- 官方 DeepSeek Harness 引擎，`dsh` 在 PATH 里
  （见 https://github.com/deepseek-ai/deepseek-harness）
- systemd 用户会话（推荐，用于后台服务）

### 安装

```bash
git clone https://github.com/LTX888888/deepseek-harness-desktop.git
cd deepseek-harness-desktop
./install.sh
```

就这三步。脚本会自动检查并安装 GTK/WebKit 依赖、找到 `dsh` 引擎、
写入 `dsh-web` systemd 用户服务、把壳装到
`~/.local/share/deepseek-harness-desktop` 并创建桌面图标。
然后双击桌面上的 **DeepSeek Harness** 图标，或运行：

```bash
deepseek-harness-desktop
```

自定义地址或端口：`./install.sh --host 127.0.0.1 --port 3080`

`--host` 是引擎监听的地址。即使监听局域网或 Tailscale 地址，桌面壳
在本机仍固定打开 http://127.0.0.1:3080，安装脚本会自动加一个本机
回环代理（`dsh-loopback.socket`）把 127.0.0.1 转发到监听地址。
这一步对登录很关键：官方账号登录只认 `localhost`、`127.0.0.1`、
`[::1]` 这类带端口的本机地址回调，用 Tailscale 或局域网地址打开
界面点「更多 → 登录」必然失败。登录请在桌面壳里完成（或本机浏览器
打开 http://127.0.0.1:3080）。

### 常见问题

**窗口空白。** 先看服务：`systemctl --user status dsh-web`，
没运行就 `systemctl --user start dsh-web`。

**3080 端口被占。** 换端口重跑：`./install.sh --port 3081`。

**想让其他设备访问。** 只在可信网络下用 `--host 0.0.0.0` 重装，
或绑定你的 VPN/Tailscale 地址。默认 127.0.0.1 仅本机。注意官方
账号登录仍必须在本机用回环地址完成，用 Tailscale/局域网地址登录
会失败。

**「更多 → 登录」失败。** 多半是用非本机地址打开的界面。官方登录
只认 `localhost` / `127.0.0.1` / `[::1]` 带端口的回调。请用桌面壳
（固定打开 http://127.0.0.1:3080）；引擎监听 Tailscale/局域网地址
时，再确认回环代理已启用：
`systemctl --user status dsh-loopback.socket`。

**数据在哪。** 引擎数据在你的 DeepSeek Harness 工作区；
壳的状态（窗口位置、Cookie）在 `~/.local/share/dsh-app`。
本壳不上传任何数据。

### 许可证

MIT，见 [LICENSE](LICENSE)。DeepSeek Harness 本身是 DeepSeek 的独立
项目；本壳是社区独立封装，与 DeepSeek 无隶属关系。
