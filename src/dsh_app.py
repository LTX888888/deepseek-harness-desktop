#!/usr/bin/env python3
"""DeepSeek Harness native Linux shell (GTK3 + WebKit2GTK).

Embeds the official dsh-web service page; official core untouched.
External links open in the system browser. New-window requests to the
local service load in this window (returning the same WebView from the
"create" signal aborts WebKitGTK with a WindowFeatures assertion --
that was the More -> Login crash).
"""
import json, os, re, subprocess, time
from urllib.parse import urlparse
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gtk, WebKit2, GLib, Gdk

STATE_FILE = os.path.expanduser("~/.local/share/dsh-app/window-state.json")
HOST = os.environ.get("DSH_HOST", "127.0.0.1")
PORT = os.environ.get("DSH_PORT", "3080")
LOCAL_HOST = HOST
ICON = os.environ.get("DSH_ICON", os.path.expanduser("~/.local/share/deepseek-harness-desktop/icon.png"))

def dsh_url():
    # Start the engine and, when present, the loopback proxy that keeps
    # 127.0.0.1 answering while the engine binds a LAN/Tailscale address.
    subprocess.run(["systemctl", "--user", "start", "dsh-web.service"],
                   check=False)
    subprocess.run(["systemctl", "--user", "start", "dsh-loopback.socket"],
                   check=False)
    for _ in range(30):
        out = subprocess.run(
            ["journalctl", "--user", "-u", "dsh-web.service", "--no-pager", "-n", "200"],
            capture_output=True, text=True).stdout
        # The journal URL carries the bind address, which may not be
        # loopback; take only its token and always open the loopback
        # address, the only one official account login callbacks accept.
        tokens = re.findall(r"http://[^\s/]+:" + PORT + r"/\?token=([\w\-]+)", out)
        if tokens:
            return f"http://{HOST}:{PORT}/?token={tokens[-1]}"
        time.sleep(1)
    return f"http://{HOST}:{PORT}/"

class App(Gtk.Window):
    def __init__(self):
        super().__init__(title="DeepSeek Harness")
        self.set_wmclass("deepseek-harness", "DeepSeek Harness")
        self.set_icon_from_file(ICON)
        w, h, x, y = 1280, 820, None, None
        try:
            st = json.load(open(STATE_FILE))
            w, h, x, y = st.get("w", w), st.get("h", h), st.get("x"), st.get("y")
        except Exception:
            pass
        self.set_default_size(w, h)
        if x is not None and y is not None:
            self.move(x, y)

        # Native header bar with menu
        hb = Gtk.HeaderBar(title="DeepSeek Harness", show_close_button=True)
        self.set_titlebar(hb)
        back = Gtk.Button.new_from_icon_name("go-previous-symbolic", Gtk.IconSize.BUTTON)
        back.set_tooltip_text("后退")
        back.connect("clicked", lambda *_: self.view.go_back())
        fwd = Gtk.Button.new_from_icon_name("go-next-symbolic", Gtk.IconSize.BUTTON)
        fwd.set_tooltip_text("前进")
        fwd.connect("clicked", lambda *_: self.view.go_forward())
        reload_b = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        reload_b.set_tooltip_text("刷新 (Ctrl+R)")
        reload_b.connect("clicked", lambda *_: self.view.reload())
        hb.pack_start(back); hb.pack_start(fwd); hb.pack_start(reload_b)

        menu = Gtk.Menu()
        for label, cb in [
            ("刷新", lambda *_: self.view.reload()),
            ("在浏览器中打开", lambda *_: self.open_external(self.view.get_uri())),
            ("放大", lambda *_: self.zoom(0.1)),
            ("缩小", lambda *_: self.zoom(-0.1)),
            ("恢复缩放", lambda *_: self.view.set_zoom_level(1.0)),
            ("退出", lambda *_: self.close()),
        ]:
            item = Gtk.MenuItem(label=label)
            item.connect("activate", cb)
            menu.append(item)
        menu.show_all()
        menu_btn = Gtk.MenuButton()
        menu_btn.set_image(Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.BUTTON))
        menu_btn.set_popup(menu)
        hb.pack_end(menu_btn)

        data_dir = os.path.expanduser("~/.local/share/dsh-app")
        os.makedirs(data_dir, exist_ok=True)
        ctx = WebKit2.WebContext.new_with_website_data_manager(
            WebKit2.WebsiteDataManager(base_data_directory=data_dir,
                                       base_cache_directory=os.path.join(data_dir, "cache")))
        ctx.get_cookie_manager().set_persistent_storage(
            os.path.join(data_dir, "cookies.sqlite"),
            WebKit2.CookiePersistentStorage.SQLITE)
        self.view = WebKit2.WebView.new_with_context(ctx)
        s = self.view.get_settings()
        s.set_enable_developer_extras(False)
        s.set_javascript_can_open_windows_automatically(True)
        self.view.connect("decide-policy", self.on_decide_policy)
        self.add(self.view)
        self.connect("key-press-event", self.on_key)
        self.connect("configure-event", self.on_configure)
        self.view.load_uri(dsh_url())

        # Tray icon (Xfce): click toggles window visibility
        try:
            tray = Gtk.StatusIcon()
            tray.set_from_file(ICON)
            tray.set_tooltip_text("DeepSeek Harness")
            tray.connect("activate", self.on_tray)
            self.tray = tray
        except Exception:
            self.tray = None

    def zoom(self, delta):
        self.view.set_zoom_level(max(0.5, min(2.0, self.view.get_zoom_level() + delta)))

    def open_external(self, uri):
        if uri:
            subprocess.Popen(["xdg-open", uri],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def on_tray(self, *_):
        if self.get_visible():
            self.hide()
        else:
            self.show_all(); self.present()

    def on_key(self, _win, event):
        ctrl = event.state & Gdk.ModifierType.CONTROL_MASK
        if ctrl and event.keyval in (Gdk.KEY_r, Gdk.KEY_R):
            self.view.reload(); return True
        if ctrl and event.keyval in (Gdk.KEY_q, Gdk.KEY_Q):
            self.close(); return True
        if ctrl and event.keyval in (Gdk.KEY_plus, Gdk.KEY_equal):
            self.zoom(0.1); return True
        if ctrl and event.keyval == Gdk.KEY_minus:
            self.zoom(-0.1); return True
        return False

    def on_configure(self, *_):
        try:
            w, h = self.get_size()
            x, y = self.get_position()
            os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
            json.dump({"w": w, "h": h, "x": x, "y": y}, open(STATE_FILE, "w"))
        except Exception:
            pass
        return False

    def on_decide_policy(self, view, decision, decision_type):
        if decision_type == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
            req = decision.get_navigation_action().get_request()
            uri = req.get_uri() if req else None
            if uri:
                host = urlparse(uri).hostname or ""
                if host in (LOCAL_HOST, "127.0.0.1", "localhost", "::1"):
                    self.view.load_uri(uri)      # login etc.: stay in window
                else:
                    self.open_external(uri)       # external: system browser
            decision.ignore()
            return True
        # Normal navigation (incl. login redirects) stays in-window.
        return False

win = App()
win.connect("destroy", Gtk.main_quit)
win.show_all()
Gtk.main()
