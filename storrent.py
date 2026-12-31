#!/usr/bin/env python3
"""STorrent Pro — free, ad-free BitTorrent client by Smartupworld."""
import sys
import os
import re
import json
import time
import shutil
import random
import ctypes
import getpass
import tempfile
import datetime
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
import base64
import hashlib
import hmac
import ipaddress
import queue
import secrets
import socket
import threading
import struct
import zlib
import bisect
from array import array
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import libtorrent as lt
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QInputDialog, QLabel,
    QSpinBox, QDoubleSpinBox, QCheckBox, QTabWidget, QTextEdit, QPlainTextEdit,
    QMessageBox, QSplitter, QSystemTrayIcon, QMenu, QStyle, QDialog, QListWidget,
    QStackedWidget, QFormLayout, QLineEdit, QComboBox, QGroupBox, QTreeWidget,
    QTreeWidgetItem, QGridLayout, QStyledItemDelegate, QStyleOptionProgressBar,
    QAbstractItemView, QProgressBar, QSlider
)
from PyQt6.QtGui import (
    QAction, QPalette, QColor, QDesktopServices, QIcon, QPainter, QPen, QKeySequence
)
from PyQt6.QtCore import QTimer, Qt, QUrl, QThread, pyqtSignal, QPointF
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
try:                                   # built-in player (2.2); the app still works without it
    from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
    from PyQt6.QtMultimediaWidgets import QVideoWidget
    HAS_PLAYER = True
except Exception:
    HAS_PLAYER = False


# ----------------------------------------------------------------------------
# Constants & paths
# ----------------------------------------------------------------------------
APP_NAME = "STorrent Pro"
APP_VERSION = "2.2.1"

# Peer flags differ between libtorrent versions (e.g. utp_socket is gone in 2.1) - never assume they exist.
def _pf(*names):
    v = 0
    for n in names:
        v |= int(getattr(lt.peer_info, n, 0))
    return v
PF_SEED = _pf("seed")
PF_UTP = _pf("utp_socket")
PF_ENC = _pf("rc4_encrypted", "plaintext_encrypted")
ORG = "Smartupworld"
IS_WIN = sys.platform == "win32"
MUTEX_NAME = "STorrentProMutex"          # the installer uses the same name (AppMutex)
INCOMPLETE_EXT = ".!st"

try:
    _user = re.sub(r"[^A-Za-z0-9]", "", getpass.getuser()) or "user"
except Exception:
    _user = "user"
IPC_NAME = f"STorrentPro-{_user}"


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def is_portable():
    # Portable mode: a file called portable.txt next to STorrent.exe keeps all data in a "Data" folder there.
    return os.path.exists(os.path.join(app_dir(), "portable.txt"))


def _data_dir():
    if os.environ.get("STORRENT_DATA_DIR"):          # used by the automatic tests
        return os.environ["STORRENT_DATA_DIR"]
    if is_portable():
        return os.path.join(app_dir(), "Data")
    if IS_WIN:
        return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "STorrent")
    return os.path.join(os.path.expanduser("~"), ".storrent")


DATA_DIR = _data_dir()


def _is_packaged():
    # True when running as an MSIX package (Microsoft Store). Registry/firewall tricks do not work there.
    if not IS_WIN:
        return False
    try:
        n = ctypes.c_uint32(0)
        return ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(n), None) != 15700
    except Exception:
        return False


IS_PACKAGED = _is_packaged()
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
STATE_DIR = os.path.join(DATA_DIR, "state")
SESSION_FILE = os.path.join(DATA_DIR, "session.dat")
LEGACY_CONFIG = os.path.join(os.path.expanduser("~"), ".storrent_config.json")
LEGACY_STATE = os.path.join(os.path.expanduser("~"), ".storrent_state")

DEFAULT_DL = os.path.join(os.path.expanduser("~"), "Downloads")
MEDIA_EXTS = ('.mp4', '.mkv', '.avi', '.mov', '.m4v', '.wmv', '.mp3', '.flac', '.m4a',
              '.wav', '.ogg', '.webm', '.ts')
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

DEFAULTS = {
    # General
    "theme": "System", "start_with_windows": False, "start_minimized": True,
    "append_incomplete_ext": False, "preallocate": False, "prevent_standby": True,
    "notify_complete": True, "check_updates": True, "watch_clipboard": False,
    "builtin_player": True,
    # When a download completes
    "run_on_complete": False, "run_on_complete_cmd": "", "defender_scan": False,
    "when_done_action": "Nothing",
    # Privacy
    "anonymous_mode": False,
    # UI
    "confirm_delete_torrent": True, "confirm_delete_tracker": True, "confirm_exit": True,
    "alt_row_colors": True, "speed_in_title": False, "limits_in_status": True,
    "fine_priorities": False, "confirm_critical_seeder": True,
    "minimize_btn_to_tray": False, "always_show_tray": True, "close_btn_to_tray": True,
    "single_click_tray": False, "balloon_notifications": True, "always_activate_tray": True,
    "dont_start_auto": False, "activate_on_add": True, "ask_save_dir": False,
    "dbl_click_seeding": "Open Folder", "dbl_click_downloading": "Show Properties",
    # Directories
    "use_default_save_path": True, "save_path": DEFAULT_DL,
    "move_completed_enabled": False, "completed_path": DEFAULT_DL,
    "append_label_to_path": False, "only_move_from_default": True,
    "store_torrents_enabled": False, "store_torrents_path": "",
    "move_finished_torrents": False, "finished_torrents_path": "",
    "watch_enabled": False, "watch_path": "", "delete_loaded_torrents": False,
    # Connection
    "listen_port": 31405, "randomize_port_start": False, "enable_upnp": True,
    "enable_natpmp": True, "add_firewall_rule": True, "bind_interface": "",
    "proxy_type": "(none)", "proxy_host": "", "proxy_port": 8080, "proxy_auth": False,
    "proxy_user": "", "proxy_pass": "", "proxy_hostnames": True, "proxy_p2p": True,
    "disable_leaks": False, "vpn_kill_switch": True,
    # Remote control (web page for phone / other PC)
    "webui_enabled": False, "webui_port": 8090, "webui_user": "admin", "webui_pass_hash": "",
    "webui_salt": "", "webui_lan_only": True,
    # Bandwidth
    "max_ul_kbps": 0, "max_dl_kbps": 0, "max_connections": 500,
    "max_peers_per_torrent": 100, "upload_slots": 8,
    # BitTorrent
    "enable_dht": True, "enable_lsd": True, "enable_pex": True, "enable_utp": True,
    "encryption": "Enabled", "blocklist_path": "",
    # Transfer cap
    "transfer_cap_enabled": False, "transfer_cap_gb": 500.0, "transfer_cap_period": "Monthly",
    "cap_used_bytes": 0, "cap_period_key": "",
    # Queueing
    "active_limit": 8, "active_downloads": 5, "active_seeds": 5,
    "dont_count_slow": True, "seed_ratio_limit": 0.0, "seed_time_limit_min": 0,
    # Scheduler / speed limiter
    "scheduler_enabled": False, "scheduler_start_hour": 9, "scheduler_end_hour": 18,
    "scheduler_days": [0, 1, 2, 3, 4, 5, 6], "scheduler_dl_kbps": 500, "scheduler_ul_kbps": 100,
    # Labels / RSS
    "labels": ["Movies", "Software", "Music", "Games"],
    "rss_feeds": [], "rss_filters": [], "rss_auto_download": False, "rss_refresh_min": 30,
    # Internal state
    "torrent_labels": {}, "finished_hashes": [], "goal_done": [], "stored_torrents": {},
    "rss_seen": [], "recent_folders": [], "table_header_state": "",
    "torrent_bandwidth": {}, "user_limits": {},
}
BANDWIDTH_WEIGHTS = {"High": 3, "Normal": 2, "Low": 1}
WHEN_DONE_ACTIONS = ["Nothing", "Exit STorrent", "Sleep", "Hibernate", "Shut down"]
MAX_HTTP_BYTES = 20 * 1024 * 1024     # biggest RSS feed / .torrent file we download


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def app_icon():
    for n in ("storrent.ico", "storrent.png"):
        p = resource_path(n)
        if os.path.exists(p):
            return QIcon(p)
    return QApplication.style().standardIcon(QStyle.StandardPixmap.SP_DriveNetIcon)


def fmt_bytes(size):
    size = float(size or 0)
    for unit in ['B', 'kB', 'MB', 'GB', 'TB']:
        if abs(size) < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def fmt_speed(rate):
    return f"{fmt_bytes(rate)}/s"


def fmt_eta(remaining, rate):
    if rate <= 0 or remaining <= 0:
        return "∞" if remaining > 0 else ""
    secs = int(remaining / rate)
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    if d:
        return f"{d}d {h}h"
    if h:
        return f"{h}h {m}m"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"


def ih_of(h):
    try:
        return str(h.info_hash())
    except Exception:
        return str(h.info_hashes().get_best())


def request_resume(h):
    try:
        h.save_resume_data(lt.torrent_handle.save_info_dict)
        return True
    except Exception:
        try:
            h.save_resume_data()
            return True
        except Exception:
            return False


def alert_mask():
    try:
        c = lt.alert_category
        return int(c.error) | int(c.status) | int(c.storage)
    except Exception:
        c = lt.alert.category_t
        return int(c.error_notification) | int(c.status_notification) | int(c.storage_notification)


def in_time_window(start_hour, end_hour, hour):
    """True if hour is inside [start, end); a window like 22 -> 6 runs overnight. start == end = all day."""
    if start_hour == end_hour:
        return True
    if start_hour < end_hour:
        return start_hour <= hour < end_hour
    return hour >= start_hour or hour < end_hour


def expand_command(cmd, values):
    """Fills %N %F %D %L %I %Z placeholders in the user's 'run when complete' command."""
    out = cmd
    for k, v in values.items():
        out = out.replace("%" + k, str(v))
    return out


def fmt_peer(ip):
    host, port = ip[0], ip[1]
    return f"[{host}]:{port}" if ":" in str(host) else f"{host}:{port}"


def system_uptime_seconds():
    if IS_WIN:
        try:
            ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
            return ctypes.windll.kernel32.GetTickCount64() / 1000.0
        except Exception:
            return 1e9
    try:
        with open("/proc/uptime") as f:
            return float(f.read().split()[0])
    except Exception:
        return 1e9


def push_recent(lst, item, keep=10):
    item = (item or "").strip()
    if not item:
        return list(lst)
    out = [item] + [x for x in lst if os.path.normcase(x) != os.path.normcase(item)]
    return out[:keep]


def share_ratio(s):
    denom = max(s.all_time_download, s.total_wanted, 1)
    return s.all_time_upload / denom


def seeding_seconds(s):
    v = getattr(s, "seeding_duration", None)
    if v is not None:
        try:
            return v.total_seconds()
        except AttributeError:
            return float(v)
    return float(getattr(s, "seeding_time", 0))


def error_text(s):
    try:
        if s.errc.value():
            return s.errc.message()
    except Exception:
        pass
    return ""


def local_interfaces():
    """{interface name: [ip, ...]} for interfaces that are up. None if it cannot be read."""
    try:
        import psutil
        stats = psutil.net_if_stats()
        out = {}
        for name, addrs in psutil.net_if_addrs().items():
            if name in stats and not stats[name].isup:
                continue
            out[name] = [a.address.split("%")[0] for a in addrs if a.family in (2, 23, 10)]
        return out
    except Exception:
        return None


def interface_present(wanted, ifaces):
    """Is the bound interface (a name or an IP address) still there? None = unknown."""
    wanted = (wanted or "").strip()
    if not wanted or ifaces is None:
        return None
    w = wanted.lower()
    for name, ips in ifaces.items():
        if name.lower() == w or w in (ip.lower() for ip in ips):
            return True
    return False


def split_limit(total, items, min_share=8 * 1024):
    """Share a global speed limit (bytes/s) by weight. items = {key: (weight, current_rate)}.
    A torrent that uses less than half of its share keeps only a bit more than it uses, and the rest
    goes to the others, so no bandwidth is wasted. Returns {key: limit}."""
    if total <= 0 or not items:
        return {}
    pool, out, remaining = dict(items), {}, float(total)
    while pool:
        wsum = sum(w for w, _ in pool.values()) or 1
        slow = None
        for k, (w, rate) in pool.items():
            share = remaining * w / wsum
            if rate < share / 2:
                slow = k, max(min_share, min(int(rate * 1.5), int(share)))
                break
        if slow is None:
            for k, (w, _) in pool.items():
                out[k] = max(min_share, int(remaining * w / wsum))
            break
        k, lim = slow
        out[k] = lim
        remaining = max(0.0, remaining - lim)
        del pool[k]
    return out


def readonly_item(text=""):
    it = QTableWidgetItem(text)
    it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return it


def set_cell(table, row, col, text, data=None):
    it = table.item(row, col)
    if it is None:
        it = readonly_item()
        table.setItem(row, col, it)
    if it.text() != text:
        it.setText(text)
    if data is not None and it.data(Qt.ItemDataRole.UserRole) != data:
        it.setData(Qt.ItemDataRole.UserRole, data)


# ----------------------------------------------------------------------------
# Windows integration (startup, file association, sleep, firewall)
# ----------------------------------------------------------------------------
def launch_command(extra=""):
    if getattr(sys, "frozen", False):
        cmd = f'"{sys.executable}"'
    else:
        py = sys.executable
        pyw = os.path.join(os.path.dirname(py), "pythonw.exe")
        if os.path.exists(pyw):
            py = pyw
        cmd = f'"{py}" "{os.path.abspath(__file__)}"'
    return f"{cmd} {extra}".strip()


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def startup_folder_file():
    """Fallback when the Run key cannot be written: a small file in the user's Startup folder."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", f"{APP_NAME}.cmd")


def _run_key_value():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return winreg.QueryValueEx(k, APP_NAME)[0]
    except OSError:
        return None


def is_autostart():
    if not IS_WIN or IS_PACKAGED:
        return False
    return bool(_run_key_value()) or os.path.exists(startup_folder_file())


AUTOSTART_ERROR = ""


def set_autostart(enabled, minimized=True):
    """Start with Windows on/off. Writes the Run key and reads it back; if Windows or security
    software blocks that, uses the Startup folder. Returns True when the result is what was asked;
    the reason for a failure is left in AUTOSTART_ERROR."""
    global AUTOSTART_ERROR
    AUTOSTART_ERROR = ""
    if not IS_WIN or IS_PACKAGED:
        return False
    import winreg
    cmd = launch_command("--minimized" if minimized else "")
    sfile = startup_folder_file()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enabled:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
    except OSError as e:
        AUTOSTART_ERROR = f"registry: {e}"
    reg_ok = (_run_key_value() == cmd) if enabled else (_run_key_value() is None)
    try:
        if enabled and not reg_ok:
            os.makedirs(os.path.dirname(sfile), exist_ok=True)
            with open(sfile, "w", encoding="utf-8") as f:
                f.write(f'@echo off\r\nstart "" {cmd}\r\n')
            return True
        if os.path.exists(sfile) and (not enabled or reg_ok):
            os.remove(sfile)                     # one way of starting only, never two
    except OSError as e:
        AUTOSTART_ERROR = (AUTOSTART_ERROR + f"; startup folder: {e}").strip("; ")
        return False
    if not reg_ok and not AUTOSTART_ERROR:
        AUTOSTART_ERROR = "Windows did not keep the startup entry"
    return reg_ok


def register_associations():
    """Make STorrent the handler for .torrent files and magnet: links (current user)."""
    if not IS_WIN:
        return False
    import winreg
    open_cmd = launch_command('"%1"')
    icon = f'"{sys.executable}",0'

    def put(path, name, value):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    try:
        c = r"Software\Classes"
        put(rf"{c}\.torrent", "", "STorrent.Torrent")
        put(rf"{c}\.torrent", "Content Type", "application/x-bittorrent")
        put(rf"{c}\STorrent.Torrent", "", "BitTorrent File")
        put(rf"{c}\STorrent.Torrent\DefaultIcon", "", icon)
        put(rf"{c}\STorrent.Torrent\shell\open\command", "", open_cmd)
        put(rf"{c}\magnet", "", "URL:Magnet Link")
        put(rf"{c}\magnet", "URL Protocol", "")
        put(rf"{c}\magnet\DefaultIcon", "", icon)
        put(rf"{c}\magnet\shell\open\command", "", open_cmd)
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
        return True
    except OSError:
        return False


def set_keep_awake(on):
    if IS_WIN:
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))


def firewall_rule(add):
    """Adds/removes the inbound firewall rule. Shows one Windows admin (UAC) prompt."""
    if not IS_WIN or IS_PACKAGED:
        return
    if add:
        params = (f'advfirewall firewall add rule name="{APP_NAME}" dir=in action=allow '
                  f'program="{sys.executable}" enable=yes')
    else:
        params = f'advfirewall firewall delete rule name="{APP_NAME}"'
    ctypes.windll.shell32.ShellExecuteW(None, "runas", "netsh", params, None, 0)


# ----------------------------------------------------------------------------
# Themes — Fusion style + explicit palettes so text is always readable
# ----------------------------------------------------------------------------
def build_palette(dark):
    p = QPalette()
    if dark:
        c = {"win": "#2d2d30", "text": "#f0f0f0", "base": "#1e1e1e", "alt": "#262629",
             "btn": "#3a3a3d", "hl": "#0a7acc", "tip": "#3a3a3d", "dis": "#808080", "link": "#4ea3ff"}
    else:
        c = {"win": "#f3f3f3", "text": "#1a1a1a", "base": "#ffffff", "alt": "#f4f7fb",
             "btn": "#ececec", "hl": "#0078d7", "tip": "#ffffe1", "dis": "#9a9a9a", "link": "#0063b1"}
    R = QPalette.ColorRole
    G = QPalette.ColorGroup
    for group in (G.Active, G.Inactive):
        p.setColor(group, R.Window, QColor(c["win"]))
        p.setColor(group, R.WindowText, QColor(c["text"]))
        p.setColor(group, R.Base, QColor(c["base"]))
        p.setColor(group, R.AlternateBase, QColor(c["alt"]))
        p.setColor(group, R.ToolTipBase, QColor(c["tip"]))
        p.setColor(group, R.ToolTipText, QColor(c["text"]))
        p.setColor(group, R.Text, QColor(c["text"]))
        p.setColor(group, R.Button, QColor(c["btn"]))
        p.setColor(group, R.ButtonText, QColor(c["text"]))
        p.setColor(group, R.BrightText, QColor("#ff4040"))
        p.setColor(group, R.Highlight, QColor(c["hl"]))
        p.setColor(group, R.HighlightedText, QColor("#ffffff"))
        p.setColor(group, R.Link, QColor(c["link"]))
        p.setColor(group, R.PlaceholderText, QColor(c["dis"]))
    for role in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(G.Disabled, role, QColor(c["dis"]))
    p.setColor(G.Disabled, R.Window, QColor(c["win"]))
    p.setColor(G.Disabled, R.Base, QColor(c["win"]))
    p.setColor(G.Disabled, R.Button, QColor(c["btn"]))
    return p


def system_is_dark():
    try:
        return QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        pass
    if IS_WIN:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        except OSError:
            pass
    return False


# ----------------------------------------------------------------------------
# Widgets
# ----------------------------------------------------------------------------
class ProgressDelegate(QStyledItemDelegate):
    """Draws a progress bar in cells whose UserRole holds a float 0..1."""

    def paint(self, painter, option, index):
        val = index.data(Qt.ItemDataRole.UserRole)
        if not isinstance(val, float):
            return super().paint(painter, option, index)
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        opt = QStyleOptionProgressBar()
        opt.rect = option.rect.adjusted(3, 3, -3, -3)
        opt.minimum, opt.maximum = 0, 1000
        opt.progress = int(max(0.0, min(1.0, val)) * 1000)
        opt.text = f"{val * 100:.1f}%"
        opt.textVisible = True
        opt.state = QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Horizontal
        opt.palette = option.palette
        QApplication.style().drawControl(QStyle.ControlElement.CE_ProgressBar, opt, painter)


class SpeedGraph(QWidget):
    POINTS = 300

    def __init__(self):
        super().__init__()
        self.dl = deque([0] * self.POINTS, maxlen=self.POINTS)
        self.ul = deque([0] * self.POINTS, maxlen=self.POINTS)
        self.info = ""
        self.setMinimumHeight(140)

    def add(self, d, u, info=""):
        self.dl.append(d)
        self.ul.append(u)
        self.info = info
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        p.fillRect(self.rect(), pal.color(QPalette.ColorRole.Base))
        r = self.rect().adjusted(70, 12, -12, -28)
        top = max(max(self.dl), max(self.ul), 10 * 1024) * 1.15
        grid = QColor(pal.color(QPalette.ColorRole.Text))
        grid.setAlpha(40)
        p.setPen(QPen(grid, 1))
        for i in range(5):
            y = r.bottom() - r.height() * i / 4
            p.drawLine(int(r.left()), int(y), int(r.right()), int(y))
            p.setPen(pal.color(QPalette.ColorRole.Text))
            p.drawText(4, int(y) + 4, fmt_speed(top * i / 4))
            p.setPen(QPen(grid, 1))
        step = r.width() / (self.POINTS - 1)
        for series, color in ((self.dl, QColor("#2e9f4b")), (self.ul, QColor("#2f7fd6"))):
            p.setPen(QPen(color, 2))
            pts = [QPointF(r.left() + i * step, r.bottom() - r.height() * v / top) for i, v in enumerate(series)]
            for a, b in zip(pts, pts[1:]):
                p.drawLine(a, b)
        p.setPen(QColor("#2e9f4b"))
        p.drawText(int(r.left()), self.height() - 8, f"■ Download {fmt_speed(self.dl[-1])}")
        p.setPen(QColor("#2f7fd6"))
        p.drawText(int(r.left()) + 190, self.height() - 8, f"■ Upload {fmt_speed(self.ul[-1])}")
        p.setPen(pal.color(QPalette.ColorRole.Text))
        p.drawText(int(r.left()) + 380, self.height() - 8, self.info)


# ----------------------------------------------------------------------------
# Background workers
# ----------------------------------------------------------------------------
def _local(tag):
    return tag.rsplit('}', 1)[-1]


def parse_feed(xml_data, feed_url):
    items = []
    root = ET.fromstring(xml_data)
    for node in root.iter():
        if _local(node.tag) not in ("item", "entry"):
            continue
        title, link = "Unknown", ""
        for ch in node:
            tag = _local(ch.tag)
            if tag == "title" and ch.text:
                title = ch.text.strip()
            elif tag == "link":
                link = link or (ch.text or ch.attrib.get("href", "")).strip()
            elif tag == "enclosure" and ch.attrib.get("url"):
                link = ch.attrib["url"]
            elif tag.lower() == "magneturi" and ch.text:
                link = ch.text.strip()
        items.append({"title": title, "feed": feed_url, "link": link})
    return items


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={'User-Agent': f'{APP_NAME}/{APP_VERSION}'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(MAX_HTTP_BYTES + 1)
    if len(data) > MAX_HTTP_BYTES:
        raise ValueError("file is too big (over 20 MB)")
    return data


def _ver_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:4])


class UpdateWorker(QThread):
    found = pyqtSignal(str)   # newest version string, only if newer than this one

    def run(self):
        try:
            data = json.loads(http_get(
                "https://api.github.com/repos/smartupworldwebsolutions/storrent/releases/latest", 10))
            tag = str(data.get("tag_name", "")).lstrip("vV")
            if tag and _ver_tuple(tag) > _ver_tuple(APP_VERSION):
                self.found.emit(tag)
        except Exception:
            pass   # offline or rate-limited: stay silent


class RssWorker(QThread):
    done = pyqtSignal(list)

    def __init__(self, feeds):
        super().__init__()
        self.feeds = feeds

    def run(self):
        out = []
        for url in self.feeds:
            try:
                out.extend(parse_feed(http_get(url), url))
            except Exception as e:
                out.append({"title": f"Feed error: {e}", "feed": url, "link": "", "error": True})
        self.done.emit(out)


class UrlTorrentWorker(QThread):
    done = pyqtSignal(str, str)   # (temp file path or "", error)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            data = http_get(self.url, 30)
            fd, path = tempfile.mkstemp(suffix=".torrent", dir=DATA_DIR)
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            self.done.emit(path, "")
        except Exception as e:
            self.done.emit("", str(e))


def defender_exe():
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),):
        p = os.path.join(base, "Windows Defender", "MpCmdRun.exe")
        if os.path.exists(p):
            return p
    return ""


class ScanWorker(QThread):
    """Scans a finished download with Microsoft Defender (built into Windows). Never blocks the window."""
    done = pyqtSignal(str, str)   # (name, result text)

    def __init__(self, name, path):
        super().__init__()
        self.name, self.path = name, path

    def run(self):
        exe = defender_exe()
        if not exe:
            self.done.emit(self.name, "Microsoft Defender was not found on this PC.")
            return
        try:
            flags = 0x08000000 if IS_WIN else 0          # CREATE_NO_WINDOW
            r = subprocess.run([exe, "-Scan", "-ScanType", "3", "-File", self.path],
                               capture_output=True, text=True, timeout=3600, creationflags=flags)
            if r.returncode == 0:
                self.done.emit(self.name, "no threats found")
            elif r.returncode == 2:
                self.done.emit(self.name, "THREAT FOUND - Microsoft Defender handled it, check Windows Security")
            else:
                self.done.emit(self.name, f"scan ended with code {r.returncode}")
        except Exception as e:
            self.done.emit(self.name, f"scan failed: {e}")


# ----------------------------------------------------------------------------
# Streaming (2.2): buffer the start (and the last pieces) of a file, then play it
# ----------------------------------------------------------------------------
STREAM_MIN_BUFFER = 5 * 1024 * 1024
STREAM_MAX_BUFFER = 20 * 1024 * 1024


def stream_buffer_target(size):
    """How many bytes from the start of a file must be ready before playing: about 2%, 5-20 MB."""
    return max(0, min(size, max(STREAM_MIN_BUFFER, min(STREAM_MAX_BUFFER, int(size * 0.02)))))


def stream_piece_plan(offset, size, piece_len, target):
    """Pieces needed to start playing a file. Returns (head_pieces, tail_pieces).
    head = pieces covering the first `target` bytes, tail = the last 2 pieces of the file
    (MP4/MKV players read the index at the end before playing)."""
    if size <= 0 or piece_len <= 0:
        return [], []
    first = offset // piece_len
    last = (offset + size - 1) // piece_len
    head_end = min(last, (offset + max(target, 1) - 1) // piece_len)
    head = list(range(first, head_end + 1))
    tail = [p for p in sorted({max(first, last - 1), last}) if p > head_end]
    return head, tail


def stream_buffer_status(have, head, tail):
    """have(piece) -> bool. Returns (fraction 0..1, ready). The head counts only while it is contiguous."""
    need = len(head) + len(tail)
    if need == 0:
        return 1.0, True
    contiguous = 0
    for p in head:
        if not have(p):
            break
        contiguous += 1
    tail_done = sum(1 for p in tail if have(p))
    done = contiguous + tail_done
    return done / need, done == need


def pick_stream_file(fs):
    """Index of the largest media file (or the largest file) in a file_storage."""
    idxs = list(range(fs.num_files()))
    if not idxs:
        return None
    media = [i for i in idxs if fs.file_path(i).lower().replace(INCOMPLETE_EXT, "").endswith(MEDIA_EXTS)]
    return max(media or idxs, key=lambda i: fs.file_size(i))


class StreamDialog(QDialog):
    """Shows a buffer bar while the start of a file downloads, then plays it."""
    def __init__(self, client, h, idx=None):
        super().__init__(client)
        self.client, self.h, self.idx = client, h, idx
        self.head, self.tail, self.prepared = [], [], False
        self.setWindowTitle("Stream - buffering")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        self.lbl = QLabel("Getting torrent info...")
        self.lbl.setWordWrap(True)
        lay.addWidget(self.lbl)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        lay.addWidget(self.bar)
        self.info = QLabel("")
        lay.addWidget(self.info)
        row = QHBoxLayout()
        row.addStretch()
        self.btn_now = QPushButton("Play now")
        self.btn_now.setToolTip("Start playing before the buffer is full (may stutter)")
        self.btn_now.clicked.connect(self.play_now)
        row.addWidget(self.btn_now)
        bc = QPushButton("Cancel")
        bc.clicked.connect(self.reject)
        row.addWidget(bc)
        lay.addLayout(row)
        st = h.status()
        if st.flags & lt.torrent_flags.paused:
            h.unset_flags(lt.torrent_flags.auto_managed)
            h.resume()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(500)
        self.check()

    def prepare(self):
        h = self.h
        ti = h.torrent_file()
        fs = ti.files()
        if self.idx is None:
            self.idx = pick_stream_file(fs)
        if self.idx is None:
            return False
        h.set_flags(lt.torrent_flags.sequential_download)
        prios = h.file_priorities()
        if self.idx < len(prios) and prios[self.idx] < 7:
            prios[self.idx] = 7
            h.prioritize_files(prios)
        size = fs.file_size(self.idx)
        self.size = size
        self.name = os.path.basename(fs.file_path(self.idx)).replace(INCOMPLETE_EXT, "")
        self.head, self.tail = stream_piece_plan(fs.file_offset(self.idx), size, ti.piece_length(),
                                                 stream_buffer_target(size))
        for n, p in enumerate(self.head + self.tail):
            try:
                h.set_piece_deadline(p, 1000 + n * 200)     # ask peers for these pieces first
            except Exception:
                pass
        self.prepared = True
        return True

    def check(self):
        try:
            if not self.h.is_valid():
                self.reject()
                return
            if not self.prepared:
                if not self.h.has_metadata() or not self.prepare():
                    return
            frac, ready = stream_buffer_status(self.h.have_piece, self.head, self.tail)
            self.bar.setValue(int(frac * 1000))
            self.lbl.setText(f"Buffering <b>{self.name}</b> ({fmt_bytes(self.size)})")
            s = self.h.status()
            self.info.setText(f"{frac * 100:.0f}% of the buffer  ·  {fmt_speed(s.download_payload_rate)}  ·  "
                              f"{s.num_peers} peers")
            if ready:
                self.play_now()
        except Exception as e:
            self.client.log(f"Stream error: {e}")

    def play_now(self):
        if not self.prepared:
            return
        self.timer.stop()
        self.accept()
        self.client.play_path_now(self.h, self.idx)

    def reject(self):
        self.timer.stop()
        super().reject()

def fmt_clock(ms):
    s = max(0, int(ms // 1000))
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class PlayerWindow(QWidget):
    """Built-in video/audio player (Qt Multimedia, FFmpeg inside). Plays a file while it downloads."""
    def __init__(self, path, on_fallback=None):
        super().__init__(None, Qt.WindowType.Window)
        self.path, self.on_fallback, self._seeking = path, on_fallback, False
        self.setWindowTitle(f"{os.path.basename(path)} - {APP_NAME} Player")
        self.setWindowIcon(app_icon())
        self.resize(960, 600)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.video = QVideoWidget()
        self.video.setStyleSheet("background: black;")
        lay.addWidget(self.video, 1)
        self.controls = QWidget()
        cl = QHBoxLayout(self.controls)
        cl.setContentsMargins(8, 4, 8, 6)
        self.btn_play = QPushButton("⏸")
        self.btn_play.setFixedWidth(40)
        self.btn_play.setToolTip("Play / pause (Space)")
        self.btn_play.clicked.connect(self.toggle_play)
        cl.addWidget(self.btn_play)
        self.lbl_time = QLabel("0:00 / 0:00")
        cl.addWidget(self.lbl_time)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderPressed.connect(lambda: setattr(self, "_seeking", True))
        self.seek.sliderReleased.connect(self.do_seek)
        cl.addWidget(self.seek, 1)
        cl.addWidget(QLabel("🔊"))
        self.vol = QSlider(Qt.Orientation.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setValue(80)
        self.vol.setFixedWidth(90)
        cl.addWidget(self.vol)
        bf = QPushButton("⛶")
        bf.setToolTip("Full screen (F or double-click, Esc to leave)")
        bf.setFixedWidth(36)
        bf.clicked.connect(self.toggle_fullscreen)
        cl.addWidget(bf)
        bo = QPushButton("Open in other player")
        bo.setToolTip("Open this file in your default player (for example VLC)")
        bo.clicked.connect(self.fallback)
        cl.addWidget(bo)
        lay.addWidget(self.controls)

        self.audio = QAudioOutput()
        self.audio.setVolume(0.8)
        self.vol.valueChanged.connect(lambda v: self.audio.setVolume(v / 100))
        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video)
        self.player.durationChanged.connect(self.on_duration)
        self.player.positionChanged.connect(self.on_position)
        self.player.playbackStateChanged.connect(self.on_state)
        self.player.errorOccurred.connect(self.on_error)
        for key, slot in (("Space", self.toggle_play), ("F", self.toggle_fullscreen), ("Esc", self.leave_fullscreen),
                          ("Right", lambda: self.jump(10000)), ("Left", lambda: self.jump(-10000)),
                          ("Up", lambda: self.vol.setValue(self.vol.value() + 5)),
                          ("Down", lambda: self.vol.setValue(self.vol.value() - 5))):
            a = QAction(self)
            a.setShortcut(key)
            a.triggered.connect(slot)
            self.addAction(a)
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def on_state(self, state):
        self.btn_play.setText("⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶")

    def on_duration(self, d):
        self.seek.setRange(0, max(0, d))
        self.on_position(self.player.position())

    def on_position(self, pos):
        if not self._seeking:
            self.seek.setValue(pos)
        self.lbl_time.setText(f"{fmt_clock(pos)} / {fmt_clock(self.player.duration())}")

    def do_seek(self):
        self._seeking = False
        self.player.setPosition(self.seek.value())

    def jump(self, ms):
        self.player.setPosition(max(0, self.player.position() + ms))

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.leave_fullscreen()
        else:
            self.controls.hide()
            self.showFullScreen()

    def leave_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.controls.show()

    def mouseDoubleClickEvent(self, _):
        self.toggle_fullscreen()

    def on_error(self, *_):
        msg = self.player.errorString() or "This file cannot be played here."
        self.player.stop()
        r = QMessageBox.question(self, "Player", f"{msg}\n\nOpen it in your default player instead?")
        if r == QMessageBox.StandardButton.Yes:
            self.fallback()
        else:
            self.close()

    def fallback(self):
        self.player.pause()
        if self.on_fallback:
            self.on_fallback(self.path)
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.path))
        self.close()

    def closeEvent(self, e):
        try:
            self.player.stop()
            self.player.setSource(QUrl())
        except Exception:
            pass
        super().closeEvent(e)


# ----------------------------------------------------------------------------
# File converter (2.2): PyAV (FFmpeg inside). Runs in a QThread, never blocks the window.
# ----------------------------------------------------------------------------
CONVERT_PRESETS = {
    "Phone - MP4 720p": {"ext": ".mp4", "height": 720, "crf": 23, "audio": "aac", "abr": 128000},
    "Tablet / TV - MP4 1080p": {"ext": ".mp4", "height": 1080, "crf": 21, "audio": "aac", "abr": 160000},
    "Audio only - MP3": {"ext": ".mp3", "height": None, "audio": "libmp3lame", "abr": 192000},
    "Quick MP4 (no re-encode, fast)": {"ext": ".mp4", "remux": True},
}
REMUX_OK = {"h264", "hevc", "aac", "mp3", "ac3", "eac3", "alac", "opus", "mpeg4"}


class ConvertCancelled(Exception):
    pass


def scaled_size(w, h, max_h):
    """Keep the aspect ratio, never upscale, even numbers (H.264 needs them)."""
    if not w or not h:
        return 0, 0
    if max_h and h > max_h:
        w, h = w * max_h / h, max_h
    return max(2, int(w) // 2 * 2), max(2, int(h) // 2 * 2)


def convert_output_name(src, preset):
    base = os.path.splitext(os.path.basename(src.replace(INCOMPLETE_EXT, "")))[0]
    tag = preset.split(" - ")[0].split(" (")[0].replace(" / ", "-").replace(" ", "")
    return os.path.join(os.path.dirname(src), f"{base} ({tag}){CONVERT_PRESETS[preset]['ext']}")


def convert_media(src, dst, preset, progress=None, cancelled=lambda: False):
    """Convert src to dst with a CONVERT_PRESETS entry. progress(0..1). Raises on error."""
    import av
    cfg = CONVERT_PRESETS[preset]
    inp = av.open(src)
    out = None
    ok = False
    try:
        duration = (inp.duration / av.time_base) if inp.duration else 0
        v_in = next((x for x in inp.streams.video), None)
        a_in = next((x for x in inp.streams.audio), None)
        if cfg.get("height") is None and not cfg.get("remux") and a_in is None:
            raise ValueError("This file has no sound to convert.")
        if v_in is None and a_in is None:
            raise ValueError("This file has no video or audio.")
        out = av.open(dst, "w")

        def tick(t):
            if cancelled():
                raise ConvertCancelled()
            if progress and duration and t is not None:
                progress(min(1.0, max(0.0, float(t) / duration)))

        if cfg.get("remux"):
            streams = [x for x in (v_in, a_in) if x is not None]
            bad = [x.codec_context.name for x in streams if x.codec_context.name not in REMUX_OK]
            if bad:
                raise ValueError(f"'{', '.join(bad)}' cannot go into MP4 without re-encoding. "
                                 "Use the Phone or Tablet preset instead.")
            omap = {x: out.add_stream_from_template(x) for x in streams}
            for pkt in inp.demux(*streams):
                if pkt.dts is None:
                    continue
                t = float(pkt.pts * pkt.time_base) if pkt.pts is not None else None
                pkt.stream = omap[pkt.stream]
                out.mux(pkt)
                tick(t)
        else:
            use_video = cfg.get("height") is not None and v_in is not None
            ov = oa = resampler = None
            if use_video:
                rate = v_in.average_rate or 30
                ov = out.add_stream("libx264", rate=rate)
                vw, vh = scaled_size(v_in.codec_context.width, v_in.codec_context.height, cfg["height"])
                ov.codec_context.width, ov.codec_context.height = vw, vh
                ov.codec_context.pix_fmt = "yuv420p"
                ov.codec_context.options = {"crf": str(cfg["crf"]), "preset": "veryfast"}
            if a_in is not None:
                arate = a_in.codec_context.sample_rate or 44100
                if cfg["audio"] == "aac" and arate not in (44100, 48000, 32000, 22050, 24000, 16000):
                    arate = 48000
                oa = out.add_stream(cfg["audio"], rate=arate)
                oa.codec_context.bit_rate = cfg["abr"]
                oa.codec_context.layout = "stereo"
                resampler = av.AudioResampler(format=oa.codec_context.format.name, layout="stereo", rate=arate)
            wanted = [x for x in ((v_in if use_video else None), a_in) if x is not None]
            for pkt in inp.demux(*wanted):
                for frame in pkt.decode():
                    if pkt.stream is v_in and ov is not None:
                        f2 = frame.reformat(width=vw, height=vh, format="yuv420p")
                        for p in ov.encode(f2):
                            out.mux(p)
                    elif pkt.stream is a_in and oa is not None:
                        frame.pts = None
                        for rf in resampler.resample(frame):
                            for p in oa.encode(rf):
                                out.mux(p)
                    tick(frame.time)
            if oa is not None:
                for rf in resampler.resample(None):
                    for p in oa.encode(rf):
                        out.mux(p)
            for o in (ov, oa):
                if o is not None:
                    for p in o.encode(None):
                        out.mux(p)
        ok = True
        if progress:
            progress(1.0)
    finally:
        inp.close()
        if out is not None:
            out.close()
        if not ok:
            try:
                os.remove(dst)
            except OSError:
                pass


class ConvertWorker(QThread):
    progress = pyqtSignal(int)          # 0..1000
    done = pyqtSignal(str)              # "" = ok, else the error

    def __init__(self, src, dst, preset):
        super().__init__()
        self.src, self.dst, self.preset, self.stop = src, dst, preset, False

    def run(self):
        try:
            convert_media(self.src, self.dst, self.preset, lambda f: self.progress.emit(int(f * 1000)),
                          lambda: self.stop)
            self.done.emit("")
        except ConvertCancelled:
            self.done.emit("Cancelled.")
        except Exception as e:
            self.done.emit(str(e) or e.__class__.__name__)


class ConvertDialog(QDialog):
    """Right-click > Convert: make a copy that plays on a phone, tablet/TV, or just the audio."""
    def __init__(self, client, src):
        super().__init__(client)
        self.client, self.src, self.worker = client, src, None
        self.setWindowTitle("Convert for another device")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"<b>{os.path.basename(src)}</b>"))
        form = QFormLayout()
        self.cmb = QComboBox()
        self.cmb.addItems(list(CONVERT_PRESETS))
        self.cmb.currentTextChanged.connect(self.update_out)
        form.addRow("Make it for:", self.cmb)
        orow = QHBoxLayout()
        self.out = QLineEdit()
        orow.addWidget(self.out)
        bb = QPushButton("...")
        bb.setFixedWidth(30)
        bb.clicked.connect(self.browse)
        orow.addWidget(bb)
        form.addRow("Save as:", orow)
        lay.addLayout(form)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        lay.addWidget(self.bar)
        self.msg = QLabel("Quick MP4 only changes the container (seconds). The others re-encode (can take a while).")
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        row = QHBoxLayout()
        row.addStretch()
        self.btn_go = QPushButton("Convert")
        self.btn_go.clicked.connect(self.start)
        row.addWidget(self.btn_go)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        row.addWidget(self.btn_close)
        lay.addLayout(row)
        self.update_out(self.cmb.currentText())

    def update_out(self, preset):
        self.out.setText(convert_output_name(self.src, preset))

    def browse(self):
        p, _ = QFileDialog.getSaveFileName(self, "Save converted file as", self.out.text())
        if p:
            self.out.setText(p)

    def start(self):
        dst = self.out.text().strip()
        if not dst or os.path.abspath(dst) == os.path.abspath(self.src):
            self.msg.setText("Choose a different file name for the converted copy.")
            return
        try:
            import av  # noqa: F401
        except Exception:
            self.msg.setText("The converter is not included in this build.")
            return
        self.btn_go.setEnabled(False)
        self.cmb.setEnabled(False)
        self.btn_close.setText("Cancel")
        self.msg.setText("Converting...")
        self.worker = ConvertWorker(self.src, dst, self.cmb.currentText())
        self.worker.progress.connect(self.bar.setValue)
        self.worker.done.connect(self.finished_convert)
        self.worker.start()

    def finished_convert(self, err):
        self.btn_close.setText("Close")
        self.btn_go.setEnabled(True)
        self.cmb.setEnabled(True)
        dst = self.worker.dst
        self.worker = None
        if err:
            self.msg.setText(f"Not converted: {err}")
            self.client.log(f"Convert failed: {os.path.basename(self.src)}: {err}")
        else:
            self.msg.setText(f"Done: {dst}")
            self.client.log(f"Converted {os.path.basename(self.src)} -> {dst}")
            self.client.notify("Conversion finished", os.path.basename(dst))

    def close(self):
        if self.worker is not None:
            self.worker.stop = True
            return
        super().close()

    def closeEvent(self, e):
        if self.worker is not None:
            self.worker.stop = True
            self.worker.wait(5000)
        super().closeEvent(e)


# ----------------------------------------------------------------------------
# Remote control (2.2): small web page + JSON API to control STorrent from a phone
# ----------------------------------------------------------------------------
WEBUI_ITERATIONS = 200_000


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), WEBUI_ITERATIONS).hex()


def check_basic_auth(header, user, pass_hash, salt):
    """True if an HTTP 'Authorization: Basic ...' header matches the saved user and password hash."""
    if not header or not pass_hash or not salt or not header.startswith("Basic "):
        return False
    try:
        u, _, pw = base64.b64decode(header[6:]).decode("utf-8").partition(":")
    except Exception:
        return False
    ok_user = hmac.compare_digest(u.encode(), (user or "").encode())
    ok_pass = hmac.compare_digest(hash_password(pw, salt), pass_hash)
    return ok_user and ok_pass


def client_allowed(ip, lan_only=True):
    """Home network (and this PC) only, unless the user allowed the internet."""
    try:
        a = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return False
    if getattr(a, "ipv4_mapped", None):
        a = a.ipv4_mapped
    if a.is_loopback:
        return True
    return (a.is_private or a.is_link_local) if lan_only else True


def lan_addresses():
    out = []
    try:
        sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sk.connect(("192.0.2.1", 80))          # no packet is sent; only picks the LAN address
        out.append(sk.getsockname()[0])
        sk.close()
    except Exception:
        pass
    return out or ["127.0.0.1"]


WEBUI_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>STorrent Pro remote</title>
<style>
:root{--bg:#f4f5f7;--card:#fff;--fg:#1d1f23;--mut:#6b7280;--acc:#0078d7;--bar:#e5e7eb}
@media(prefers-color-scheme:dark){:root{--bg:#15171a;--card:#202327;--fg:#e8eaed;--mut:#9aa0a6;--bar:#33373c}}
body{margin:0;font:15px system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--fg)}
header{position:sticky;top:0;background:var(--acc);color:#fff;padding:10px 14px;display:flex;gap:10px;align-items:center}
header b{flex:1}main{padding:10px;max-width:760px;margin:auto}
form{display:flex;gap:6px;margin-bottom:10px}input{flex:1;padding:10px;border-radius:8px;border:1px solid var(--bar);
background:var(--card);color:var(--fg)}button{padding:8px 12px;border:0;border-radius:8px;background:var(--acc);color:#fff;font-size:14px}
button.g{background:var(--bar);color:var(--fg)}button.r{background:#d9534f}
.c{background:var(--card);border-radius:10px;padding:10px 12px;margin-bottom:8px}
.n{font-weight:600;word-break:break-all}.m{color:var(--mut);font-size:13px;margin:4px 0}
.b{height:6px;background:var(--bar);border-radius:3px;overflow:hidden}.b i{display:block;height:100%;background:var(--acc)}
.a{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
</style></head><body>
<header><b>STorrent Pro</b><span id="sp"></span></header><main>
<form id="f"><input id="u" placeholder="Paste a magnet link or .torrent URL" autocomplete="off"><button>Add</button></form>
<div id="l">Loading...</div></main>
<script>
function fb(n){var u=['B','kB','MB','GB','TB'],i=0;while(n>=1024&&i<4){n/=1024;i++}return n.toFixed(1)+' '+u[i]}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function post(p,b){return fetch(p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(){setTimeout(load,1200)})}
function act(h,a){if(a.indexOf('remove')==0&&!confirm(a=='remove_data'?'Remove and DELETE the files?':'Remove from the list?'))return;post('/api/action',{hash:h,action:a})}
function load(){fetch('/api/torrents').then(function(r){return r.json()}).then(function(d){
document.getElementById('sp').textContent='\u2193 '+fb(d.dl)+'/s  \u2191 '+fb(d.ul)+'/s';
var h='';d.torrents.forEach(function(t){h+='<div class="c"><div class="n">'+esc(t.name)+'</div><div class="m">'+esc(t.state)+
' \u00b7 '+(t.progress*100).toFixed(1)+'% of '+fb(t.size)+' \u00b7 \u2193 '+fb(t.dl)+'/s \u2191 '+fb(t.ul)+'/s</div>'+
'<div class="b"><i style="width:'+(t.progress*100)+'%"></i></div><div class="a">'+
(t.paused?'<button onclick="act(\''+t.hash+'\',\'start\')">\u25b6 Start</button>':'<button class="g" onclick="act(\''+t.hash+'\',\'stop\')">\u25a0 Stop</button>')+
'<button class="g" onclick="act(\''+t.hash+'\',\'remove\')">Remove</button><button class="r" onclick="act(\''+t.hash+'\',\'remove_data\')">Remove + files</button></div></div>'});
document.getElementById('l').innerHTML=h||'<div class="c">No torrents.</div>'})}
document.getElementById('f').onsubmit=function(e){e.preventDefault();var u=document.getElementById('u');if(u.value.trim()){post('/api/add',{url:u.value.trim()});u.value=''}};
load();setInterval(load,2500);
</script></body></html>"""


class WebRemote:
    """HTTP server on its own thread. It never touches libtorrent: it reads `snapshot` (written by the
    window every second) and puts commands in `actions`, which the window runs on its own thread."""
    def __init__(self, port, user, pass_hash, salt, lan_only=True, host=""):
        self.user, self.pass_hash, self.salt, self.lan_only = user, pass_hash, salt, lan_only
        self.snapshot = {"torrents": [], "dl": 0, "ul": 0, "version": APP_VERSION}
        self.actions = queue.Queue()
        remote = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "STorrent"
            sys_version = ""

            def log_message(self, *a):
                pass

            def _send(self, code, body, ctype="application/json"):
                data = body if isinstance(body, bytes) else body.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype + "; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Frame-Options", "DENY")
                if code == 401:
                    self.send_header("WWW-Authenticate", 'Basic realm="STorrent Pro", charset="UTF-8"')
                self.end_headers()
                self.wfile.write(data)

            def _guard(self):
                if not client_allowed(self.client_address[0], remote.lan_only):
                    self._send(403, '{"error":"only allowed from your home network"}')
                    return False
                if not check_basic_auth(self.headers.get("Authorization", ""), remote.user,
                                        remote.pass_hash, remote.salt):
                    time.sleep(0.5)                       # slows down password guessing
                    self._send(401, '{"error":"login needed"}')
                    return False
                return True

            def do_GET(self):
                if not self._guard():
                    return
                path = self.path.split("?")[0]
                if path in ("/", "/index.html"):
                    self._send(200, WEBUI_PAGE, "text/html")
                elif path == "/api/torrents":
                    self._send(200, json.dumps(remote.snapshot))
                else:
                    self._send(404, '{"error":"not found"}')

            def do_POST(self):
                if not self._guard():
                    return
                # JSON only: a web page on another site cannot send this without the browser asking first
                if not self.headers.get("Content-Type", "").startswith("application/json"):
                    self._send(415, '{"error":"send JSON"}')
                    return
                try:
                    n = min(int(self.headers.get("Content-Length", "0")), 64 * 1024)
                    body = json.loads(self.rfile.read(n) or b"{}")
                except Exception:
                    self._send(400, '{"error":"bad JSON"}')
                    return
                path = self.path.split("?")[0]
                if path == "/api/add" and isinstance(body.get("url"), str) and body["url"].strip():
                    remote.actions.put(("add", body["url"].strip()))
                elif path == "/api/action" and body.get("action") in ("start", "stop", "remove", "remove_data") \
                        and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(body.get("hash", ""))):
                    remote.actions.put((body["action"], body["hash"]))
                else:
                    self._send(400, '{"error":"unknown request"}')
                    return
                self._send(202, '{"ok":true}')

        self.httpd = ThreadingHTTPServer((host, int(port)), Handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, name="webui", daemon=True)
        self.thread.start()

    def stop(self):
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass


# ----------------------------------------------------------------------------
# Peer country (2.2): countries.bin built from DB-IP Lite (CC BY 4.0) by tools/build_country_db.py
# ----------------------------------------------------------------------------
class CountryDB:
    def __init__(self, data):
        raw = zlib.decompress(data)
        if raw[:5] != b"STCC1":
            raise ValueError("not a country file")
        n4, n6 = struct.unpack_from("<II", raw, 5)
        pos = 13
        self.v4 = array("I")
        self.v4.frombytes(raw[pos:pos + 4 * n4])
        pos += 4 * n4
        self.c4 = raw[pos:pos + 2 * n4]
        pos += 2 * n4
        self.v6 = array("Q")
        self.v6.frombytes(raw[pos:pos + 8 * n6])
        pos += 8 * n6
        self.c6 = raw[pos:pos + 2 * n6]
        if sys.byteorder == "big":
            self.v4.byteswap()
            self.v6.byteswap()

    def lookup(self, ip):
        """Two-letter country code for an IP address, or "" if unknown / private."""
        try:
            a = ipaddress.ip_address(str(ip).split("%")[0])
        except ValueError:
            return ""
        if getattr(a, "ipv4_mapped", None):
            a = a.ipv4_mapped
        if a.version == 4:
            starts, codes, key = self.v4, self.c4, int(a)
        else:
            starts, codes, key = self.v6, self.c6, int(a) >> 64
        i = bisect.bisect_right(starts, key) - 1
        if i < 0:
            return ""
        cc = codes[2 * i:2 * i + 2].decode("ascii")
        return "" if cc == "--" else cc


_country_db = None


def country_of(ip):
    """Loads countries.bin the first time it is needed (about 0.1 s). Never raises."""
    global _country_db
    if _country_db is None:
        _country_db = False
        try:
            with open(resource_path("countries.bin"), "rb") as f:
                _country_db = CountryDB(f.read())
        except Exception:
            pass
    return _country_db.lookup(ip) if _country_db else ""


class CreateTorrentWorker(QThread):
    done = pyqtSignal(str, str)   # (output path, error)

    def __init__(self, src, out, trackers, comment, private, piece_size, web_seeds=()):
        super().__init__()
        self.args = (src, out, trackers, comment, private, piece_size, list(web_seeds))

    def run(self):
        src, out, trackers, comment, private, piece_size, web_seeds = self.args
        try:
            fs = lt.file_storage()
            lt.add_files(fs, src)
            if fs.num_files() == 0:
                raise ValueError("No files found in the selected location.")
            t = lt.create_torrent(fs, piece_size)
            for tier, url in enumerate(trackers):
                t.add_tracker(url, tier)
            for url in web_seeds:
                t.add_url_seed(url)
            t.set_creator(f"{APP_NAME} {APP_VERSION}")
            if comment:
                t.set_comment(comment)
            t.set_priv(private)
            lt.set_piece_hashes(t, os.path.dirname(os.path.abspath(src)))
            with open(out, "wb") as f:
                f.write(lt.bencode(t.generate()))
            self.done.emit(out, "")
        except Exception as e:
            self.done.emit("", str(e))


# ----------------------------------------------------------------------------
# Dialogs
# ----------------------------------------------------------------------------
class AddTorrentDialog(QDialog):
    def __init__(self, parent, ti, name, default_dir, labels, start_default, recent=()):
        super().__init__(parent)
        self.setWindowTitle(f"Add Torrent — {name}")
        self.resize(680, 520)
        self.ti = ti
        lay = QVBoxLayout(self)

        form = QFormLayout()
        row = QHBoxLayout()
        self.cmb_path = QComboBox()
        self.cmb_path.setEditable(True)
        self.cmb_path.addItems(push_recent(list(recent), default_dir, keep=15))
        self.cmb_path.setCurrentText(default_dir)
        self.cmb_path.setToolTip("Recently used folders are in the list")
        self.txt_path = self.cmb_path.lineEdit()
        self.txt_path.textChanged.connect(self.update_summary)
        b = QPushButton("...")
        b.setFixedWidth(35)
        b.clicked.connect(self.browse)
        row.addWidget(self.cmb_path, 1)
        row.addWidget(b)
        form.addRow("Save in:", row)
        self.cmb_label = QComboBox()
        self.cmb_label.setEditable(True)
        self.cmb_label.addItems([""] + list(labels))
        form.addRow("Label:", self.cmb_label)
        self.chk_start = QCheckBox("Start torrent")
        self.chk_start.setChecked(start_default)
        self.chk_seq = QCheckBox("Sequential download (for streaming)")
        self.chk_firstlast = QCheckBox("Download first and last pieces first (quick preview)")
        form.addRow(self.chk_start)
        form.addRow(self.chk_seq)
        form.addRow(self.chk_firstlast)
        lay.addLayout(form)

        self.tree = None
        if ti is not None:
            self.tree = QTreeWidget()
            self.tree.setHeaderLabels(["File", "Size"])
            self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            fs = ti.files()
            for i in range(fs.num_files()):
                it = QTreeWidgetItem([fs.file_path(i), fmt_bytes(fs.file_size(i))])
                it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                it.setCheckState(0, Qt.CheckState.Checked)
                it.setData(0, Qt.ItemDataRole.UserRole, fs.file_size(i))
                self.tree.addTopLevelItem(it)
            self.tree.itemChanged.connect(self.update_summary)
            lay.addWidget(self.tree)
            sel = QHBoxLayout()
            for text, state in (("Select all", True), ("Select none", False)):
                bt = QPushButton(text)
                bt.clicked.connect(lambda _, s=state: self.set_all(s))
                sel.addWidget(bt)
            sel.addStretch()
            lay.addLayout(sel)
        else:
            lay.addWidget(QLabel("File list will be available once metadata is downloaded from peers."))
            lay.addStretch()

        self.lbl_summary = QLabel()
        lay.addWidget(self.lbl_summary)
        btns = QHBoxLayout()
        btns.addStretch()
        ok = QPushButton("OK")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        btns.addWidget(ok)
        btns.addWidget(cancel)
        lay.addLayout(btns)
        self.update_summary()

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, "Save torrent in", self.txt_path.text())
        if d:
            self.txt_path.setText(d)

    def set_all(self, state):
        self.tree.blockSignals(True)
        for i in range(self.tree.topLevelItemCount()):
            self.tree.topLevelItem(i).setCheckState(0, Qt.CheckState.Checked if state else Qt.CheckState.Unchecked)
        self.tree.blockSignals(False)
        self.update_summary()

    def update_summary(self, *_):
        parts = []
        if self.tree:
            total = sum(self.tree.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole)
                        for i in range(self.tree.topLevelItemCount())
                        if self.tree.topLevelItem(i).checkState(0) == Qt.CheckState.Checked)
            parts.append(f"Selected: {fmt_bytes(total)}")
        path = self.txt_path.text()
        probe = path
        while probe and not os.path.exists(probe):
            parent = os.path.dirname(probe)
            if parent == probe:
                break
            probe = parent
        try:
            parts.append(f"Free space on disk: {fmt_bytes(shutil.disk_usage(probe).free)}")
        except Exception:
            pass
        self.lbl_summary.setText("   |   ".join(parts))

    def values(self):
        prios = None
        if self.tree:
            prios = [4 if self.tree.topLevelItem(i).checkState(0) == Qt.CheckState.Checked else 0
                     for i in range(self.tree.topLevelItemCount())]
        return {"save_path": self.txt_path.text().strip(), "label": self.cmb_label.currentText().strip(),
                "start": self.chk_start.isChecked(), "sequential": self.chk_seq.isChecked(),
                "first_last": self.chk_firstlast.isChecked(),
                "priorities": prios}


class CreateTorrentDialog(QDialog):
    PIECES = [("Auto", 0), ("256 kB", 256 << 10), ("512 kB", 512 << 10), ("1 MB", 1 << 20),
              ("2 MB", 2 << 20), ("4 MB", 4 << 20), ("8 MB", 8 << 20), ("16 MB", 16 << 20)]

    def __init__(self, parent):
        super().__init__(parent)
        self.main = parent
        self.setWindowTitle("Create New Torrent")
        self.resize(600, 480)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        row = QHBoxLayout()
        self.txt_src = QLineEdit()
        bf = QPushButton("Add file")
        bf.clicked.connect(self.pick_file)
        bd = QPushButton("Add folder")
        bd.clicked.connect(self.pick_dir)
        row.addWidget(self.txt_src)
        row.addWidget(bf)
        row.addWidget(bd)
        form.addRow("Source:", row)
        self.txt_trackers = QPlainTextEdit()
        self.txt_trackers.setPlaceholderText("udp://tracker.opentrackr.org:1337/announce\n(one tracker per line)")
        form.addRow("Trackers:", self.txt_trackers)
        self.txt_webseeds = QPlainTextEdit()
        self.txt_webseeds.setMaximumHeight(60)
        self.txt_webseeds.setPlaceholderText("Optional web seeds: https:// links where the same files can be downloaded (one per line)")
        form.addRow("Web seeds:", self.txt_webseeds)
        self.txt_comment = QLineEdit()
        form.addRow("Comment:", self.txt_comment)
        self.cmb_piece = QComboBox()
        self.cmb_piece.addItems([p[0] for p in self.PIECES])
        form.addRow("Piece size:", self.cmb_piece)
        self.chk_private = QCheckBox("Private torrent (no DHT/PEX)")
        self.chk_seed = QCheckBox("Start seeding")
        self.chk_seed.setChecked(True)
        form.addRow(self.chk_private)
        form.addRow(self.chk_seed)
        lay.addLayout(form)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        lay.addWidget(self.progress)
        btns = QHBoxLayout()
        btns.addStretch()
        self.btn_create = QPushButton("Create and save as...")
        self.btn_create.clicked.connect(self.create)
        close = QPushButton("Close")
        close.clicked.connect(self.reject)
        btns.addWidget(self.btn_create)
        btns.addWidget(close)
        lay.addLayout(btns)
        self.worker = None

    def pick_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select file")
        if f:
            self.txt_src.setText(f)

    def pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select folder")
        if d:
            self.txt_src.setText(d)

    def create(self):
        src = self.txt_src.text().strip()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Create Torrent", "Choose a file or folder first.")
            return
        default = os.path.join(os.path.dirname(src), os.path.basename(src.rstrip("/\\")) + ".torrent")
        out, _ = QFileDialog.getSaveFileName(self, "Save .torrent", default, "Torrent Files (*.torrent)")
        if not out:
            return
        trackers = [t.strip() for t in self.txt_trackers.toPlainText().splitlines() if t.strip()]
        self.btn_create.setEnabled(False)
        self.progress.show()
        self.worker = CreateTorrentWorker(src, out, trackers, self.txt_comment.text().strip(),
                                          self.chk_private.isChecked(),
                                          self.PIECES[self.cmb_piece.currentIndex()][1],
                                          [w.strip() for w in self.txt_webseeds.toPlainText().splitlines() if w.strip()])
        self.worker.done.connect(lambda o, e: self.finished_create(o, e, src))
        self.worker.start()

    def finished_create(self, out, err, src):
        self.progress.hide()
        self.btn_create.setEnabled(True)
        if err:
            QMessageBox.warning(self, "Create Torrent", f"Failed: {err}")
            return
        if self.chk_seed.isChecked():
            self.main.add_torrent_file(out, interactive=False, save_dir=os.path.dirname(os.path.abspath(src)))
        QMessageBox.information(self, "Create Torrent", f"Torrent saved:\n{out}")
        self.accept()


class PreferencesDialog(QDialog):
    PAGES = ["General", "Privacy", "UI Settings", "Directories", "When Complete", "Connection", "Bandwidth",
             "BitTorrent", "Transfer Cap", "Queueing", "Scheduler", "Label", "RSS Feeds", "Remote Control"]

    def __init__(self, config, parent):
        super().__init__(parent)
        self.main = parent
        self.setWindowTitle(f"Preferences — {APP_NAME}")
        self.resize(860, 600)
        self.config = json.loads(json.dumps(config))
        self._binds = []

        layout = QHBoxLayout(self)
        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(165)
        self.nav_list.addItems(self.PAGES)
        self.nav_list.currentRowChanged.connect(self.switch_page)
        layout.addWidget(self.nav_list)

        right = QVBoxLayout()
        self.header_banner = QLabel("  General")
        self.header_banner.setFixedHeight(32)
        self.header_banner.setStyleSheet(
            "background-color: #0078D7; color: white; font-weight: bold; font-size: 14px; border-radius: 2px;")
        right.addWidget(self.header_banner)
        self.pages = QStackedWidget()
        right.addWidget(self.pages)
        for name in self.PAGES:
            getattr(self, "page_" + name.lower().replace(" ", "_"))()

        btn_box = QHBoxLayout()
        btn_box.addStretch()
        for text, slot in (("OK", self.save_and_accept), ("Cancel", self.reject), ("Apply", self.apply_only)):
            b = QPushButton(text)
            b.setFixedWidth(80)
            b.clicked.connect(slot)
            btn_box.addWidget(b)
        right.addLayout(btn_box)
        layout.addLayout(right)
        self.nav_list.setCurrentRow(0)

    # -- binding helpers --------------------------------------------------
    def chk(self, key, text):
        w = QCheckBox(text)
        w.setChecked(bool(self.config.get(key, DEFAULTS.get(key, False))))
        self._binds.append((key, w))
        return w

    def spin(self, key, lo, hi, suffix=""):
        w = QSpinBox()
        w.setRange(lo, hi)
        w.setValue(int(self.config.get(key, DEFAULTS.get(key, 0))))
        if suffix:
            w.setSuffix(suffix)
        self._binds.append((key, w))
        return w

    def dspin(self, key, lo, hi, step=0.1, suffix=""):
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setSingleStep(step)
        w.setValue(float(self.config.get(key, DEFAULTS.get(key, 0.0))))
        if suffix:
            w.setSuffix(suffix)
        self._binds.append((key, w))
        return w

    def combo(self, key, items):
        w = QComboBox()
        w.addItems(items)
        w.setCurrentText(str(self.config.get(key, DEFAULTS.get(key, items[0]))))
        self._binds.append((key, w))
        return w

    def line(self, key, password=False, placeholder=""):
        w = QLineEdit(str(self.config.get(key, DEFAULTS.get(key, ""))))
        if password:
            w.setEchoMode(QLineEdit.EchoMode.Password)
        if placeholder:
            w.setPlaceholderText(placeholder)
        self._binds.append((key, w))
        return w

    def path_row(self, key, file_filter=None):
        row = QHBoxLayout()
        w = self.line(key)
        b = QPushButton("...")
        b.setFixedWidth(35)

        def browse():
            if file_filter:
                f, _ = QFileDialog.getOpenFileName(self, "Select file", w.text(), file_filter)
            else:
                f = QFileDialog.getExistingDirectory(self, "Select Directory", w.text())
            if f:
                w.setText(f)
        b.clicked.connect(browse)
        row.addWidget(w)
        row.addWidget(b)
        return row

    def text_list(self, key):
        w = QPlainTextEdit("\n".join(self.config.get(key, DEFAULTS.get(key, []))))
        self._binds.append((key, w))
        return w

    def new_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        self.pages.addWidget(page)
        return lay

    @staticmethod
    def grid(group, widgets, cols=2):
        g = QGridLayout(group)
        for i, w in enumerate(widgets):
            g.addWidget(w, i // cols, i % cols)
        return g

    # -- pages -------------------------------------------------------------
    def page_general(self):
        lay = self.new_page()
        grp = QGroupBox("Windows Integration")
        gl = QVBoxLayout(grp)
        if IS_WIN:
            self.config["start_with_windows"] = is_autostart()
        c1 = self.chk("start_with_windows", "Start STorrent when Windows starts")
        c2 = self.chk("start_minimized", "Start minimized to the tray")
        if not IS_WIN:
            c1.setEnabled(False)
        if IS_PACKAGED:
            c1.setEnabled(False)
            c1.setText("Start with Windows: turn on in Windows Settings > Apps > Startup")
            c2.setText("When Windows starts it, open minimized to the tray")
        gl.addWidget(c1)
        gl.addWidget(c2)
        if is_portable():
            gl.addWidget(QLabel(f"Portable mode: all data is kept in {DATA_DIR}"))
        b = QPushButton("Make STorrent the default app for .torrent files and magnet links")
        b.setEnabled(IS_WIN)
        b.clicked.connect(self.do_associate)
        gl.addWidget(b)
        lay.addWidget(grp)

        grp = QGroupBox("Appearance")
        fl = QFormLayout(grp)
        fl.addRow("Theme:", self.combo("theme", ["System", "Light", "Dark"]))
        lay.addWidget(grp)

        grp = QGroupBox("When Downloading")
        dl = QVBoxLayout(grp)
        dl.addWidget(self.chk("append_incomplete_ext", f"Append {INCOMPLETE_EXT} to incomplete files"))
        dl.addWidget(self.chk("preallocate", "Pre-allocate all files on disk"))
        dl.addWidget(self.chk("prevent_standby", "Prevent standby (sleep) while torrents are downloading"))
        dl.addWidget(self.chk("notify_complete", "Show a notification when a download completes"))
        dl.addWidget(self.chk("watch_clipboard", "Offer to add magnet links I copy (clipboard)"))
        c = self.chk("builtin_player", "Play streams in the built-in STorrent player (off = your default player, e.g. VLC)")
        c.setEnabled(HAS_PLAYER)
        dl.addWidget(c)
        lay.addWidget(grp)
        if not IS_PACKAGED:
            grp = QGroupBox("Updates")
            ul = QVBoxLayout(grp)
            ul.addWidget(self.chk("check_updates", "Tell me when a new version is out (checks GitHub, sends no personal data)"))
            lay.addWidget(grp)
        lay.addStretch()

    def do_associate(self):
        if IS_PACKAGED:
            try:
                os.startfile("ms-settings:defaultapps")
            except OSError:
                pass
            QMessageBox.information(self, "File association",
                                    "Windows Settings opened. Choose STorrent Pro as the default app for .torrent files and magnet links.")
            return
        ok = register_associations()
        QMessageBox.information(self, "File association",
                                "Done. .torrent files and magnet links now open in STorrent."
                                if ok else "Could not change the association.")

    def page_privacy(self):
        lay = self.new_page()
        grp = QGroupBox("Privacy & Telemetry")
        pl = QVBoxLayout(grp)
        lbl = QLabel(f"{APP_NAME} by {ORG} contains zero ads, zero trackers, and zero telemetry.")
        lbl.setWordWrap(True)
        pl.addWidget(lbl)
        pl.addWidget(self.chk("anonymous_mode", "Enable Anonymous Mode (hide client name, version and local IP from peers)"))
        lay.addWidget(grp)
        lay.addStretch()

    def page_ui_settings(self):
        lay = self.new_page()
        grp = QGroupBox("Display Options")
        self.grid(grp, [
            self.chk("confirm_delete_torrent", "Confirm when deleting torrents"),
            self.chk("confirm_delete_tracker", "Confirm when deleting trackers"),
            self.chk("confirm_exit", "Show confirmation dialog on exit"),
            self.chk("alt_row_colors", "Alternate list background color"),
            self.chk("speed_in_title", "Show current speed in the title bar"),
            self.chk("limits_in_status", "Show speed limits in the status bar"),
            self.chk("fine_priorities", "Use fine grained file priorities"),
            self.chk("confirm_critical_seeder", "Confirm exit if critical seeder"),
        ])
        lay.addWidget(grp)
        grp = QGroupBox("System Tray")
        self.grid(grp, [
            self.chk("minimize_btn_to_tray", "Minimize button minimizes ST to tray"),
            self.chk("always_show_tray", "Always show tray icon"),
            self.chk("close_btn_to_tray", "Close button closes ST to tray"),
            self.chk("single_click_tray", "Single click on tray icon to open"),
            self.chk("balloon_notifications", "Show balloon notifications in tray"),
            self.chk("always_activate_tray", "Always activate when clicked"),
        ])
        lay.addWidget(grp)
        grp = QGroupBox("When Adding Torrents")
        g = self.grid(grp, [self.chk("dont_start_auto", "Don't start the download automatically"),
                            self.chk("activate_on_add", "Activate the program window")])
        g.addWidget(self.chk("ask_save_dir", "Show options to choose location, files and label"), 1, 0, 1, 2)
        lay.addWidget(grp)
        grp = QGroupBox("Actions for Double Click")
        fl = QFormLayout(grp)
        acts = ["Open Folder", "Show Properties", "Start/Stop", "Play Media"]
        fl.addRow("For seeding torrents:", self.combo("dbl_click_seeding", acts))
        fl.addRow("For downloading torrents:", self.combo("dbl_click_downloading", acts))
        lay.addWidget(grp)

    def page_directories(self):
        lay = self.new_page()
        grp = QGroupBox("Location of Downloaded Files")
        gl = QVBoxLayout(grp)
        gl.addWidget(self.chk("use_default_save_path", "Put new downloads in:"))
        gl.addLayout(self.path_row("save_path"))
        r = QHBoxLayout()
        r.addWidget(self.chk("move_completed_enabled", "Move completed downloads to:"))
        r.addWidget(self.chk("append_label_to_path", "Append the torrent's label"))
        gl.addLayout(r)
        gl.addLayout(self.path_row("completed_path"))
        gl.addWidget(self.chk("only_move_from_default", "Only move from the default download directory"))
        lay.addWidget(grp)

        grp = QGroupBox("Location of .torrents")
        tl = QVBoxLayout(grp)
        tl.addWidget(self.chk("store_torrents_enabled", "Store .torrents in:"))
        tl.addLayout(self.path_row("store_torrents_path"))
        tl.addWidget(self.chk("move_finished_torrents", "Move .torrents for finished jobs to:"))
        tl.addLayout(self.path_row("finished_torrents_path"))
        r = QHBoxLayout()
        r.addWidget(self.chk("watch_enabled", "Automatically load .torrents from:"))
        r.addWidget(self.chk("delete_loaded_torrents", "Delete loaded .torrents"))
        tl.addLayout(r)
        tl.addLayout(self.path_row("watch_path"))
        lay.addWidget(grp)
        lay.addStretch()

    def page_when_complete(self):
        lay = self.new_page()
        grp = QGroupBox("When a download completes")
        fl = QFormLayout(grp)
        dscan = self.chk("defender_scan", "Scan it with Microsoft Defender (free, built into Windows)")
        dscan.setEnabled(IS_WIN)
        fl.addRow(dscan)
        fl.addRow(self.chk("run_on_complete", "Run this program / command:"))
        fl.addRow(self.line("run_on_complete_cmd", placeholder='e.g.  "C:\\Tools\\unpack.bat" "%F"'))
        help_ = QLabel("Placeholders: %N name, %F full path of the file or folder, %D save folder, "
                       "%L label, %I info hash, %Z size in bytes. Put quotes around paths.")
        help_.setWordWrap(True)
        fl.addRow(help_)
        lay.addWidget(grp)
        grp = QGroupBox("When ALL downloads are finished")
        al = QFormLayout(grp)
        al.addRow("Then:", self.combo("when_done_action", WHEN_DONE_ACTIONS))
        n = QLabel("You get 30 seconds to cancel. Also in the Options menu. Resets to Nothing after it runs once.")
        n.setWordWrap(True)
        al.addRow(n)
        lay.addWidget(grp)
        lay.addStretch()

    def page_connection(self):
        lay = self.new_page()
        grp = QGroupBox("Listening Port")
        pl = QGridLayout(grp)
        pl.addWidget(QLabel("Port used for incoming connections:"), 0, 0)
        pb = QHBoxLayout()
        sp = self.spin("listen_port", 1024, 65535)
        br = QPushButton("Random port")
        br.clicked.connect(lambda: sp.setValue(random.randint(10000, 64000)))
        pb.addWidget(sp)
        pb.addWidget(br)
        pl.addLayout(pb, 0, 1)
        pl.addWidget(self.chk("enable_upnp", "Enable UPnP port mapping"), 1, 0)
        pl.addWidget(self.chk("randomize_port_start", "Randomize port each start"), 1, 1)
        pl.addWidget(self.chk("enable_natpmp", "Enable NAT-PMP port mapping"), 2, 0)
        fw = self.chk("add_firewall_rule", "Add Windows Firewall exception")
        fw.setEnabled(IS_WIN and not IS_PACKAGED)
        pl.addWidget(fw, 2, 1)
        pl.addWidget(QLabel("Bind to network interface / VPN:"), 3, 0)
        pl.addWidget(self.line("bind_interface", placeholder="empty = any; e.g. 10.8.0.2 or VPN adapter name"), 3, 1)
        pl.addWidget(self.chk("vpn_kill_switch", "VPN kill switch: stop all transfers when this interface/VPN goes away"),
                     4, 0, 1, 2)
        lay.addWidget(grp)

        grp = QGroupBox("Proxy Server")
        prl = QGridLayout(grp)
        prl.addWidget(QLabel("Type:"), 0, 0)
        prl.addWidget(self.combo("proxy_type", ["(none)", "SOCKS4", "SOCKS5", "HTTP"]), 0, 1)
        prl.addWidget(QLabel("Proxy:"), 0, 2)
        prl.addWidget(self.line("proxy_host"), 0, 3)
        prl.addWidget(QLabel("Port:"), 0, 4)
        prl.addWidget(self.spin("proxy_port", 1, 65535), 0, 5)
        prl.addWidget(self.chk("proxy_auth", "Authentication"), 1, 0)
        prl.addWidget(QLabel("Username:"), 1, 1)
        prl.addWidget(self.line("proxy_user"), 1, 2)
        prl.addWidget(QLabel("Password:"), 1, 3)
        prl.addWidget(self.line("proxy_pass", password=True), 1, 4, 1, 2)
        prl.addWidget(self.chk("proxy_hostnames", "Use proxy for hostname lookups"), 2, 0, 1, 3)
        prl.addWidget(self.chk("proxy_p2p", "Use proxy for peer-to-peer connections"), 3, 0, 1, 3)
        lay.addWidget(grp)

        grp = QGroupBox("Proxy Privacy")
        pvl = QVBoxLayout(grp)
        pvl.addWidget(self.chk("disable_leaks",
                               "Disable features that leak identifying information (turns off UPnP, NAT-PMP, LSD; enables anonymous mode)"))
        lay.addWidget(grp)
        lay.addStretch()

    def page_bandwidth(self):
        lay = self.new_page()
        grp = QGroupBox("Global Rate Limiting (0 = Unlimited)")
        fl = QFormLayout(grp)
        fl.addRow("Maximum upload rate:", self.spin("max_ul_kbps", 0, 1000000, " kB/s"))
        fl.addRow("Maximum download rate:", self.spin("max_dl_kbps", 0, 1000000, " kB/s"))
        lay.addWidget(grp)
        grp = QGroupBox("Number of Connections")
        cl = QFormLayout(grp)
        cl.addRow("Global maximum number of connections:", self.spin("max_connections", 10, 5000))
        cl.addRow("Maximum number of connected peers per torrent:", self.spin("max_peers_per_torrent", 5, 1000))
        cl.addRow("Number of upload slots per torrent:", self.spin("upload_slots", 1, 100))
        lay.addWidget(grp)
        lay.addStretch()

    def page_bittorrent(self):
        lay = self.new_page()
        grp = QGroupBox("Basic BitTorrent Features")
        self.grid(grp, [self.chk("enable_dht", "Enable DHT Network"),
                        self.chk("enable_lsd", "Enable Local Peer Discovery"),
                        self.chk("enable_pex", "Enable Peer Exchange (PEX)"),
                        self.chk("enable_utp", "Enable bandwidth management [uTP]")])
        lay.addWidget(grp)
        grp = QGroupBox("Protocol Encryption")
        el = QFormLayout(grp)
        el.addRow("Outgoing:", self.combo("encryption", ["Enabled", "Forced", "Disabled"]))
        lay.addWidget(grp)
        grp = QGroupBox("IP Filter (ipfilter.dat / blocklist.p2p)")
        il = QFormLayout(grp)
        il.addRow("IP Blocklist Path:", self.path_row("blocklist_path", "Blocklist Files (*.p2p *.dat *.txt);;All files (*)"))
        lay.addWidget(grp)
        lay.addStretch()

    def page_transfer_cap(self):
        lay = self.new_page()
        grp = QGroupBox("Transfer Cap Settings")
        fl = QFormLayout(grp)
        fl.addRow(self.chk("transfer_cap_enabled", "Enable Transfer Cap (auto-pause all torrents when reached)"))
        fl.addRow("Cap (download + upload):", self.dspin("transfer_cap_gb", 0.1, 100000.0, 1.0, " GB"))
        fl.addRow("Reset the counter:", self.combo("transfer_cap_period", ["Monthly", "Daily", "Session"]))
        used = QLabel(f"Used so far: {fmt_bytes(self.config.get('cap_used_bytes', 0))}")
        rst = QPushButton("Reset counter now")

        def reset():
            self.config["cap_used_bytes"] = 0
            self.config["cap_reset_now"] = True
            used.setText("Used so far: 0.0 B")
        rst.clicked.connect(reset)
        fl.addRow(used, rst)
        lay.addWidget(grp)
        lay.addStretch()

    def page_queueing(self):
        lay = self.new_page()
        grp = QGroupBox("Queue Settings")
        ql = QFormLayout(grp)
        ql.addRow("Maximum number of active torrents (upload or download):", self.spin("active_limit", 1, 500))
        ql.addRow("Maximum number of active downloads:", self.spin("active_downloads", 1, 500))
        ql.addRow("Maximum number of active seeds:", self.spin("active_seeds", 1, 500))
        ql.addRow(self.chk("dont_count_slow", "Don't count slow torrents toward these limits"))
        lay.addWidget(grp)
        grp = QGroupBox("Seeding Goal (stop seeding when reached)")
        sl = QFormLayout(grp)
        sl.addRow("Minimum ratio (0 = seed forever):", self.dspin("seed_ratio_limit", 0.0, 100.0))
        sl.addRow("Minimum seeding time (0 = forever):", self.spin("seed_time_limit_min", 0, 1000000, " min"))
        lay.addWidget(grp)
        lay.addStretch()

    def page_scheduler(self):
        lay = self.new_page()
        grp = QGroupBox("Bandwidth Scheduler")
        fl = QFormLayout(grp)
        fl.addRow(self.chk("scheduler_enabled", "Enable Scheduler (limit speeds during these hours)"))
        fl.addRow("From hour (0-23):", self.spin("scheduler_start_hour", 0, 23))
        fl.addRow("To hour (0-23):", self.spin("scheduler_end_hour", 0, 23))
        days_row = QHBoxLayout()
        self.day_checks = []
        active = self.config.get("scheduler_days", DEFAULTS["scheduler_days"])
        for i, d in enumerate(WEEKDAYS):
            c = QCheckBox(d)
            c.setChecked(i in active)
            self.day_checks.append(c)
            days_row.addWidget(c)
        fl.addRow("On days:", days_row)
        fl.addRow("Limited download rate:", self.spin("scheduler_dl_kbps", 1, 1000000, " kB/s"))
        fl.addRow("Limited upload rate:", self.spin("scheduler_ul_kbps", 1, 1000000, " kB/s"))
        note = QLabel("Tip: these limits are also used by the 🐢 Limit button in the toolbar and tray menu. "
                      "A window like 22 → 6 runs overnight.")
        note.setWordWrap(True)
        fl.addRow(note)
        lay.addWidget(grp)
        lay.addStretch()

    def page_label(self):
        lay = self.new_page()
        lay.addWidget(QLabel("Labels (one per line — used in the sidebar and for completed-folder sorting):"))
        lay.addWidget(self.text_list("labels"))

    def page_rss_feeds(self):
        lay = self.new_page()
        lay.addWidget(QLabel("RSS feed URLs (one per line):"))
        lay.addWidget(self.text_list("rss_feeds"))
        fl = QFormLayout()
        fl.addRow("Refresh feeds every:", self.spin("rss_refresh_min", 5, 1440, " min"))
        fl.addRow(self.chk("rss_auto_download", "Automatically download new items matching a filter below"))
        lay.addLayout(fl)
        lay.addWidget(QLabel("Auto-download filters (one per line; words or regex, e.g.  ubuntu.*desktop ):"))
        lay.addWidget(self.text_list("rss_filters"))

    # -- collect / apply ---------------------------------------------------
    def page_remote_control(self):
        lay = self.new_page()
        grp = QGroupBox("Control STorrent from your phone or another PC")
        gl = QVBoxLayout(grp)
        gl.addWidget(self.chk("webui_enabled", "Turn on the remote control web page"))
        form = QFormLayout()
        form.addRow("Port:", self.spin("webui_port", 1024, 65535))
        form.addRow("User name:", self.line("webui_user"))
        self.webui_new_pass = QLineEdit()
        self.webui_new_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.webui_new_pass.setPlaceholderText("password is set - type to change it" if self.config.get("webui_pass_hash")
                                               else "choose a password (at least 6 characters)")
        form.addRow("Password:", self.webui_new_pass)
        gl.addLayout(form)
        gl.addWidget(self.chk("webui_lan_only", "Only allow devices on my home network (recommended)"))
        port = self.config.get("webui_port", 8090)
        urls = "  ".join(f"http://{ip}:{port}/" for ip in lan_addresses())
        info = QLabel(f"On your phone (same Wi-Fi) open: <b>{urls}</b><br>"
                      "You can see the list, add magnet links or .torrent URLs, and start, stop or remove torrents.")
        info.setWordWrap(True)
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        gl.addWidget(info)
        lay.addWidget(grp)
        lay.addStretch()

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)
        item = self.nav_list.item(index)
        if item:
            self.header_banner.setText(f"  {item.text()}")

    def collect_values(self):
        for key, w in self._binds:
            if isinstance(w, QCheckBox):
                self.config[key] = w.isChecked()
            elif isinstance(w, QDoubleSpinBox):
                self.config[key] = w.value()
            elif isinstance(w, QSpinBox):
                self.config[key] = w.value()
            elif isinstance(w, QComboBox):
                self.config[key] = w.currentText()
            elif isinstance(w, QPlainTextEdit):
                self.config[key] = [x.strip() for x in w.toPlainText().splitlines() if x.strip()]
            elif isinstance(w, QLineEdit):
                self.config[key] = w.text() if key == "proxy_pass" else w.text().strip()
        self.config["scheduler_days"] = [i for i, c in enumerate(self.day_checks) if c.isChecked()]
        pw = self.webui_new_pass.text()
        if pw and len(pw) < 6:
            QMessageBox.warning(self, "Remote Control", "The password must have at least 6 characters. It was not changed.")
            self.webui_new_pass.clear()
        elif pw:
            salt = secrets.token_hex(16)
            self.config["webui_salt"], self.config["webui_pass_hash"] = salt, hash_password(pw, salt)
            self.webui_new_pass.clear()

    def apply_only(self):
        self.collect_values()
        self.main.apply_preferences(self.config)
        self.config = json.loads(json.dumps(self.main.config))

    def save_and_accept(self):
        self.apply_only()
        self.accept()


# ----------------------------------------------------------------------------
# Main window
# ----------------------------------------------------------------------------
STATES = ['Queued', 'Checking', 'Fetching metadata', 'Downloading', 'Finished', 'Seeding',
          'Allocating', 'Checking resume']
NAV_KEYS = ["All", "Downloading", "Seeding", "Completed", "Active", "Inactive", "Stopped", "Errors"]


class STorrentClient(QMainWindow):
    def __init__(self, ipc_server, start_args):
        super().__init__()
        self.base_title = f"{APP_NAME} {APP_VERSION} — Free Edition ({ORG})"
        self.setWindowTitle(self.base_title)
        self.setWindowIcon(app_icon())
        self.resize(1280, 820)
        self.setAcceptDrops(True)

        os.makedirs(STATE_DIR, exist_ok=True)
        self.config = self.load_config()
        if self.config.get("randomize_port_start"):
            self.config["listen_port"] = random.randint(10000, 64000)

        self.handles = []
        self.handle_by_ih = {}
        self.torrent_labels = dict(self.config.get("torrent_labels", {}))
        self.finished_set = set(self.config.get("finished_hashes", []))
        self.goal_done = set(self.config.get("goal_done", []))
        self.stored_torrents = dict(self.config.get("stored_torrents", {}))
        self.rss_seen = list(self.config.get("rss_seen", []))
        self.first_last = set(self.config.get("first_last", []))
        self.torrent_bandwidth = dict(self.config.get("torrent_bandwidth", {}))
        self.user_limits = dict(self.config.get("user_limits", {}))
        self.bw_managed = set()
        self.current_filter = ("status", "All")
        self.search_query = ""
        self.session_dl = 0
        self.session_ul = 0
        self._last_totals = {}
        self.cap_paused = []
        self.alt_speed_manual = False
        self._limited = None
        self._keep_awake = False
        self._blocklist_loaded = None
        self._shutting_down = False
        self._workers = []
        self._tick = 0
        self.started_at = time.time()
        self._listen_ok = None
        self._was_downloading = False
        self._done_dialog = None
        self._last_clip = ""
        self.vpn_down = False

        self.ses = self.create_session()
        self.init_menu()
        self.init_ui()
        self.init_tray()
        self.apply_session_settings()
        self.apply_ui_settings()
        self.apply_theme()
        self.restore_saved_torrents()
        self.check_cap_period(startup=True)
        self.check_vpn()                          # VPN already down at start: stop before anything leaks
        self.webui = None
        self.update_webui()

        self.ipc = ipc_server
        self.ipc.newConnection.connect(self.on_ipc_connection)
        QApplication.clipboard().dataChanged.connect(self.on_clipboard_changed)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(1000)

        try:
            QApplication.styleHints().colorSchemeChanged.connect(lambda *_: self.apply_theme())
        except Exception:
            pass
        QApplication.instance().aboutToQuit.connect(self.shutdown)
        QTimer.singleShot(400, lambda: self.handle_args(start_args))
        if self.config.get("rss_feeds"):
            QTimer.singleShot(5000, lambda: self.fetch_rss_feeds(silent=True))
        self.log(f"{APP_NAME} {APP_VERSION} started. Data folder: {DATA_DIR}")
        self.update_worker = None
        if not IS_PACKAGED and self.config.get("check_updates", True):
            QTimer.singleShot(8000, self.check_for_updates)
            self.update_timer = QTimer(self)
            self.update_timer.timeout.connect(self.check_for_updates)
            self.update_timer.start(12 * 3600 * 1000)

    # ------------------------------------------------------------------ updates
    def check_for_updates(self):
        if self.update_worker is not None and self.update_worker.isRunning():
            return
        self.update_worker = UpdateWorker()
        self.update_worker.found.connect(self.on_update_found)
        self.update_worker.start()

    def on_update_found(self, ver):
        try:
            if getattr(self, "update_label", None) is None:
                self.update_label = QLabel()
                self.update_label.setOpenExternalLinks(True)
                self.statusBar().addPermanentWidget(self.update_label)
            self.update_label.setText(
                f"<a href='https://smartupworld.com/storrent/'>⬆ Update available: v{ver} — click to download</a>")
            self.log(f"Update available: v{ver} (you have {APP_VERSION}). Download: https://smartupworld.com/storrent/")
        except Exception:
            pass

    # ------------------------------------------------------------------ config
    def load_config(self):
        cfg = json.loads(json.dumps(DEFAULTS))
        for path in (CONFIG_FILE, LEGACY_CONFIG):
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        cfg.update(json.load(f))
                    break
                except Exception:
                    pass
        if "dark_mode" in cfg and not os.path.exists(CONFIG_FILE):
            cfg["theme"] = "Dark" if cfg.pop("dark_mode") else "Light"
        cfg.pop("dark_mode", None)
        return cfg

    def save_config(self):
        self.config["torrent_labels"] = self.torrent_labels
        self.config["finished_hashes"] = sorted(self.finished_set)
        self.config["goal_done"] = sorted(self.goal_done)
        self.config["stored_torrents"] = self.stored_torrents
        self.config["rss_seen"] = self.rss_seen[-3000:]
        self.config["first_last"] = sorted(ih for ih in self.first_last if ih in self.handle_by_ih)
        self.config["torrent_bandwidth"] = {k: v for k, v in self.torrent_bandwidth.items() if k in self.handle_by_ih}
        self.config["user_limits"] = {k: v for k, v in self.user_limits.items() if k in self.handle_by_ih}
        if hasattr(self, "table"):
            self.config["table_header_state"] = bytes(self.table.horizontalHeader().saveState().toBase64()).decode("ascii")
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            tmp = CONFIG_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2)
            os.replace(tmp, CONFIG_FILE)
        except Exception as e:
            self.log(f"Could not save settings: {e}")

    # ------------------------------------------------------------------ session
    def listen_string(self):
        port = self.config.get("listen_port", 31405)
        iface = self.config.get("bind_interface", "").strip()
        if iface:
            return f"{iface}:{port}"
        return f"0.0.0.0:{port},[::]:{port}"

    def create_session(self):
        base = {"listen_interfaces": self.listen_string(), "alert_mask": alert_mask(),
                "user_agent": f"{APP_NAME}/{APP_VERSION}"}
        if os.path.exists(SESSION_FILE):
            try:
                with open(SESSION_FILE, "rb") as f:
                    ses = lt.session(lt.read_session_params(f.read()))
                ses.apply_settings(base)
                return ses
            except Exception:
                pass
        return lt.session(base)

    def apply_session_settings(self):
        c = self.config
        leaks = c.get("disable_leaks", False)
        s = {
            "listen_interfaces": self.listen_string(),
            "outgoing_interfaces": c.get("bind_interface", "").strip(),
            "enable_dht": c.get("enable_dht", True),
            "enable_lsd": c.get("enable_lsd", True) and not leaks,
            "enable_upnp": c.get("enable_upnp", True) and not leaks,
            "enable_natpmp": c.get("enable_natpmp", True) and not leaks,
            "enable_incoming_utp": c.get("enable_utp", True),
            "enable_outgoing_utp": c.get("enable_utp", True),
            "anonymous_mode": c.get("anonymous_mode", False) or leaks,
            "connections_limit": c.get("max_connections", 500),
            "active_limit": c.get("active_limit", 8),
            "active_downloads": c.get("active_downloads", 5),
            "active_seeds": c.get("active_seeds", 5),
            "dont_count_slow_torrents": c.get("dont_count_slow", True),
            "alert_mask": alert_mask(),
        }
        enc = {"Forced": lt.enc_policy.forced, "Disabled": lt.enc_policy.disabled}.get(
            c.get("encryption"), lt.enc_policy.enabled)
        s["out_enc_policy"] = int(enc)
        s["in_enc_policy"] = int(enc)

        ptype = c.get("proxy_type", "(none)")
        auth = c.get("proxy_auth", False) and bool(c.get("proxy_user"))
        P = lt.proxy_type_t
        s["proxy_type"] = int({"SOCKS4": P.socks4,
                               "SOCKS5": P.socks5_pw if auth else P.socks5,
                               "HTTP": P.http_pw if auth else P.http,
                               "HTTPS": P.http_pw if auth else P.http}.get(ptype, P.none))
        s["proxy_hostname"] = c.get("proxy_host", "")
        s["proxy_port"] = int(c.get("proxy_port", 8080))
        s["proxy_username"] = c.get("proxy_user", "")
        s["proxy_password"] = c.get("proxy_pass", "")
        s["proxy_hostnames"] = c.get("proxy_hostnames", True)
        s["proxy_peer_connections"] = c.get("proxy_p2p", True)
        try:
            self.ses.apply_settings(s)
        except Exception as e:
            self.log(f"Some network settings were rejected: {e}")
        self._limited = None
        self.apply_rate_limits()
        self.load_blocklist()
        for h in self.handles:
            self.apply_torrent_settings(h)

    def schedule_active(self):
        c = self.config
        if not c.get("scheduler_enabled"):
            return False
        now = datetime.datetime.now()
        if now.weekday() not in c.get("scheduler_days", []):
            return False
        return in_time_window(int(c.get("scheduler_start_hour", 9)), int(c.get("scheduler_end_hour", 18)), now.hour)

    def apply_rate_limits(self):
        limited = self.alt_speed_manual or self.schedule_active()
        if limited == self._limited:
            return
        self._limited = limited
        c = self.config
        if limited:
            dl, ul = c.get("scheduler_dl_kbps", 500), c.get("scheduler_ul_kbps", 100)
        else:
            dl, ul = c.get("max_dl_kbps", 0), c.get("max_ul_kbps", 0)
        self.ses.apply_settings({"download_rate_limit": int(dl) * 1024, "upload_rate_limit": int(ul) * 1024})
        if hasattr(self, "btn_turtle"):
            self.btn_turtle.setChecked(self.alt_speed_manual)
            self.act_tray_turtle.setChecked(self.alt_speed_manual)

    def apply_torrent_settings(self, h):
        try:
            h.set_max_connections(int(self.config.get("max_peers_per_torrent", 100)))
            h.set_max_uploads(int(self.config.get("upload_slots", 8)))
            flag = getattr(lt.torrent_flags, "disable_pex", None)
            if flag is not None:
                if self.config.get("enable_pex", True):
                    h.unset_flags(flag)
                else:
                    h.set_flags(flag)
        except Exception:
            pass

    def load_blocklist(self):
        path = self.config.get("blocklist_path", "")
        stamp = (path, os.path.getmtime(path)) if path and os.path.exists(path) else (path, 0)
        if stamp == self._blocklist_loaded:
            return
        self._blocklist_loaded = stamp
        ipf = lt.ip_filter()
        count = 0
        if path and os.path.exists(path):
            rng = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3})\s*-\s*(\d{1,3}(?:\.\d{1,3}){3})")
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.startswith("#"):
                            continue
                        m = rng.search(line)
                        if m:
                            a = ".".join(str(int(x)) for x in m.group(1).split("."))
                            b = ".".join(str(int(x)) for x in m.group(2).split("."))
                            try:
                                ipf.add_rule(a, b, 1)
                                count += 1
                            except Exception:
                                pass
            except Exception as e:
                self.log(f"Blocklist error: {e}")
        self.ses.set_ip_filter(ipf)
        if path:
            self.log(f"IP blocklist loaded: {count} ranges blocked.")

    def apply_ui_settings(self):
        self.table.setAlternatingRowColors(self.config.get("alt_row_colors", True))
        self.update_tray_visibility()

    def apply_preferences(self, new):
        old = self.config
        new = dict(new)
        if new.pop("cap_reset_now", False):
            new["cap_used_bytes"] = 0
            self.resume_cap_paused()
        if IS_WIN:
            if new.get("start_with_windows") != is_autostart() or \
                    new.get("start_minimized") != old.get("start_minimized"):
                if not set_autostart(new.get("start_with_windows"), new.get("start_minimized", True)):
                    self.log(f"Start with Windows could not be changed: {AUTOSTART_ERROR}")
                    QMessageBox.warning(self, "Start with Windows",
                                        f"Windows did not accept the change ({AUTOSTART_ERROR}).\n"
                                        "Security software may be blocking it.")
                    new["start_with_windows"] = is_autostart()
            if new.get("add_firewall_rule") != old.get("add_firewall_rule"):
                firewall_rule(new.get("add_firewall_rule"))
        self.config = new
        self.save_config()
        self.apply_session_settings()
        self.apply_ui_settings()
        self.rebuild_sidebar_labels()
        self.apply_theme()
        self.check_cap_period()
        if not self.config.get("transfer_cap_enabled"):
            self.resume_cap_paused()
        self.update_webui()

    # ------------------------------------------------------------------ UI
    def init_menu(self):
        mb = self.menuBar()
        fm = mb.addMenu("&File")
        self._menu_action(fm, "Add Torrent...", "Ctrl+O", lambda: self.add_torrent_file())
        self._menu_action(fm, "Add Torrent from URL / Magnet...", "Ctrl+U", lambda: self.add_magnet_link())
        self._menu_action(fm, "Create New Torrent...", "Ctrl+N", self.open_create_torrent)
        fm.addSeparator()
        self._menu_action(fm, "Exit", "Ctrl+Q", self.quit_application)

        em = mb.addMenu("&Edit")
        self._menu_action(em, "Select All", "Ctrl+A", self.select_all)
        self._menu_action(em, "Find...", "Ctrl+F", lambda: (self.txt_search.setFocus(), self.txt_search.selectAll()))

        om = mb.addMenu("&Options")
        self._menu_action(om, "Preferences...", "Ctrl+P", self.open_preferences)
        om.addSeparator()
        self._menu_action(om, "Stop All", None, self.pause_all)
        self._menu_action(om, "Resume All", None, self.resume_all)
        om.addSeparator()
        self._menu_action(om, "Toggle Dark / Light Theme", "Ctrl+T", self.toggle_theme)
        om.addSeparator()
        wd = om.addMenu("When All Downloads Finish")
        self.when_done_actions = {}
        for name in WHEN_DONE_ACTIONS:
            a = self._menu_action(wd, name, None, lambda _=False, n=name: self.set_when_done(n))
            a.setCheckable(True)
            self.when_done_actions[name] = a
        self.sync_when_done_menu()

        hm = mb.addMenu("&Help")
        self._menu_action(hm, f"{ORG} Official Website", None,
                          lambda: QDesktopServices.openUrl(QUrl("https://smartupworld.com/storrent/")))
        self._menu_action(hm, "Report a Bug / Ask for a Feature", None,
                          lambda: QDesktopServices.openUrl(QUrl("https://github.com/smartupworldwebsolutions/storrent/issues")))
        self._menu_action(hm, "Open Data Folder", None,
                          lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(DATA_DIR)))
        self._menu_action(hm, f"About {APP_NAME}", None, self.show_about)

    def _menu_action(self, menu, text, shortcut, slot):
        a = QAction(text, self)
        if shortcut:
            a.setShortcut(shortcut)
        a.triggered.connect(slot)
        menu.addAction(a)
        return a

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        tb = QHBoxLayout()
        for text, slot, tip in (
                ("+ Add Torrent", lambda: self.add_torrent_file(), "Add a .torrent file"),
                ("+ Magnet / URL", lambda: self.add_magnet_link(), "Add a magnet link or .torrent URL"),
                ("✚ Create", self.open_create_torrent, "Create a new torrent"),
                ("Remove", lambda: self.remove_selected(False), "Remove from list"),
                ("Remove + Data", lambda: self.remove_selected(True), "Remove and delete files"),
                ("▶ Start", lambda: self.set_state_selected(False), "Start selected"),
                ("■ Stop", lambda: self.set_state_selected(True), "Stop selected (stays in the list, press Start to resume)"),
                ("⏵ Stream", self.play_largest_file, "Stream: buffer the biggest video/audio file, then play it while it downloads"),
                ("▲", lambda: self.move_queue("up"), "Higher priority: move up the queue (Ctrl+Up)"),
                ("▼", lambda: self.move_queue("down"), "Lower priority: move down the queue (Ctrl+Down)")):
            b = QPushButton(text)
            b.setToolTip(tip)
            if text in ("▲", "▼"):
                b.setFixedWidth(30)
            if text == "Remove + Data":
                b.setStyleSheet("color: #d9534f; font-weight: bold;")
            b.clicked.connect(slot)
            tb.addWidget(b)
        self.btn_turtle = QPushButton("🐢 Limit")
        self.btn_turtle.setCheckable(True)
        self.btn_turtle.setToolTip("Temporarily use the Scheduler's limited speeds")
        self.btn_turtle.clicked.connect(self.toggle_turtle)
        tb.addWidget(self.btn_turtle)
        self.chk_sequential = QCheckBox("Sequential (Stream)")
        self.chk_sequential.stateChanged.connect(self.toggle_sequential)
        tb.addWidget(self.chk_sequential)
        tb.addStretch()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filter torrents...")
        self.txt_search.setFixedWidth(180)
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.on_search_changed)
        tb.addWidget(self.txt_search)
        bp = QPushButton("⚙ Preferences")
        bp.clicked.connect(self.open_preferences)
        tb.addWidget(bp)
        main_layout.addLayout(tb)

        h_split = QSplitter(Qt.Orientation.Horizontal)
        self.sidebar = QTreeWidget()
        self.sidebar.setHeaderHidden(True)
        self.sidebar.setMinimumWidth(170)
        self.sidebar.itemClicked.connect(self.on_sidebar_clicked)
        self.torrents_root = QTreeWidgetItem(self.sidebar, ["Torrents (0)"])
        self.torrents_root.setData(0, Qt.ItemDataRole.UserRole, ("status", "All"))
        self.torrents_root.setExpanded(True)
        self.nav_items = {}
        for key in NAV_KEYS:
            it = QTreeWidgetItem(self.torrents_root, [f"{key} (0)"])
            it.setData(0, Qt.ItemDataRole.UserRole, ("status", key))
            self.nav_items[key] = it
        self.labels_root = QTreeWidgetItem(self.sidebar, ["Labels"])
        self.labels_root.setExpanded(True)
        self.label_items = {}
        self.rebuild_sidebar_labels()
        self.rss_root = QTreeWidgetItem(self.sidebar, ["Feeds (RSS)"])
        self.rss_root.setData(0, Qt.ItemDataRole.UserRole, ("feeds", ""))
        h_split.addWidget(self.sidebar)

        v_split = QSplitter(Qt.Orientation.Vertical)
        cols = ["#", "Name", "Size", "Done", "Status", "Seeds", "Peers", "Down Speed",
                "Up Speed", "ETA", "Ratio", "Label", "Bandwidth"]
        self.table = QTableWidget(0, len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnWidth(0, 38)
        self.table.setColumnWidth(3, 120)
        self.table.setColumnWidth(1, 420)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setItemDelegateForColumn(3, ProgressDelegate(self.table))
        self.table.horizontalHeaderItem(0).setToolTip("Queue order: 1 starts first. Change it with right-click > Priority")
        hdr = self.table.horizontalHeader()
        hdr.setSectionsMovable(True)
        hdr.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hdr.customContextMenuRequested.connect(self.show_header_menu)
        self._restore_header()
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        self.table.doubleClicked.connect(self.on_torrent_double_clicked)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_torrent_context_menu)
        for keys, where in (("Ctrl+Up", "up"), ("Ctrl+Down", "down"), ("Ctrl+Home", "top"), ("Ctrl+End", "bottom")):
            qa = QAction(self.table)
            qa.setShortcut(keys)
            qa.triggered.connect(lambda _=False, w=where: self.move_queue(w))
            self.table.addAction(qa)
        del_act = QAction(self.table)
        del_act.setShortcut(QKeySequence.StandardKey.Delete)
        del_act.triggered.connect(lambda: self.remove_selected(False))
        self.table.addAction(del_act)
        v_split.addWidget(self.table)

        self.tabs = QTabWidget()
        # Info
        self.general_text = QTextEdit()
        self.general_text.setReadOnly(True)
        self.tabs.addTab(self.general_text, "Info")
        # Files
        self.files_table = QTableWidget(0, 5)
        self.files_table.setHorizontalHeaderLabels(["Path", "Size", "Done", "Priority", "Streamable"])
        self.files_table.verticalHeader().setVisible(False)
        self.files_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.files_table.setColumnWidth(2, 120)
        self.files_table.setItemDelegateForColumn(2, ProgressDelegate(self.files_table))
        self.files_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.files_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.files_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.files_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.files_table.customContextMenuRequested.connect(self.show_file_context_menu)
        self.files_table.doubleClicked.connect(self.play_selected_file)
        self.tabs.addTab(self.files_table, "Files")
        # Playback
        play = QWidget()
        pl = QVBoxLayout(play)
        pl.addWidget(QLabel("Double-click a media file in the 'Files' tab, or use the button below. "
                            "Sequential mode downloads the file from start to end so it can play early."))
        b = QPushButton("⏵ Stream the Largest Media File")
        b.setFixedWidth(360)
        b.clicked.connect(self.play_largest_file)
        pl.addWidget(b)
        pl.addStretch()
        self.tabs.addTab(play, "Playback")
        # Peers
        self.peers_table = QTableWidget(0, 7)
        self.peers_table.setHorizontalHeaderLabels(["IP", "Client", "Done %", "Down Speed", "Up Speed", "Flags", "Country"])
        self.peers_table.horizontalHeaderItem(6).setToolTip("Country of the peer's IP address (IP data: DB-IP.com)")
        self.peers_table.verticalHeader().setVisible(False)
        self.peers_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.peers_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabs.addTab(self.peers_table, "Peers")
        # Trackers
        trk = QWidget()
        tl = QVBoxLayout(trk)
        self.trackers_table = QTableWidget(0, 3)
        self.trackers_table.setHorizontalHeaderLabels(["Tracker URL", "Tier", "Status"])
        self.trackers_table.verticalHeader().setVisible(False)
        self.trackers_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.trackers_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.trackers_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        tl.addWidget(self.trackers_table)
        tr = QHBoxLayout()
        for text, slot in (("Add tracker...", self.add_tracker), ("Remove tracker", self.remove_tracker),
                           ("Force re-announce", self.reannounce_selected)):
            bt = QPushButton(text)
            bt.clicked.connect(slot)
            tr.addWidget(bt)
        tr.addStretch()
        tl.addLayout(tr)
        self.tabs.addTab(trk, "Trackers")
        # Speed
        self.speed_graph = SpeedGraph()
        self.tabs.addTab(self.speed_graph, "Speed")
        # Feeds
        rss = QWidget()
        rl = QVBoxLayout(rss)
        rt = QHBoxLayout()
        br = QPushButton("Refresh Feeds")
        br.clicked.connect(lambda: self.fetch_rss_feeds())
        rt.addWidget(br)
        rt.addWidget(QLabel("Double-click an item to download it. Manage feeds and auto-download filters in Preferences › RSS Feeds."))
        rt.addStretch()
        rl.addLayout(rt)
        self.rss_table = QTableWidget(0, 3)
        self.rss_table.setHorizontalHeaderLabels(["Title", "Feed", "Torrent / Magnet Link"])
        self.rss_table.verticalHeader().setVisible(False)
        self.rss_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.rss_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.rss_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.rss_table.doubleClicked.connect(self.download_rss_item)
        rl.addWidget(self.rss_table)
        self.tabs.addTab(rss, "Feeds")
        self.rss_tab = rss
        # Log
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)
        self.tabs.addTab(self.log_view, "Log")

        v_split.addWidget(self.tabs)
        v_split.setSizes([480, 270])
        h_split.addWidget(v_split)
        h_split.setSizes([200, 1080])
        main_layout.addWidget(h_split)

        self.status_label = QLabel("Starting...")
        self.statusBar().addWidget(self.status_label, 1)
        self.port_label = QLabel()
        self.port_label.setToolTip("Green: other people can connect to you (fastest). "
                                   "Orange: only you can connect out - downloads still work, often slower. "
                                   "Turn on UPnP in Preferences > Connection or forward the port in your router.")
        self.statusBar().addPermanentWidget(self.port_label)
        self.vpn_label = QLabel("  VPN DOWN - all transfers stopped  ")
        self.vpn_label.setStyleSheet("background: #d9534f; color: white; font-weight: bold;")
        self.vpn_label.setToolTip("The network interface / VPN set in Preferences > Connection is gone. "
                                  "Transfers start again by themselves when it is back.")
        self.vpn_label.hide()
        self.statusBar().addPermanentWidget(self.vpn_label)

    def log(self, msg):
        if hasattr(self, "log_view"):
            self.log_view.appendPlainText(f"[{datetime.datetime.now():%H:%M:%S}] {msg}")

    def rebuild_sidebar_labels(self):
        self.labels_root.takeChildren()
        self.label_items = {}
        for lbl in self.config.get("labels", []):
            it = QTreeWidgetItem(self.labels_root, [lbl])
            it.setData(0, Qt.ItemDataRole.UserRole, ("label", lbl))
            self.label_items[lbl] = it

    def init_tray(self):
        self.tray_icon = QSystemTrayIcon(app_icon(), self)
        self.tray_icon.setToolTip(APP_NAME)
        self.tray_icon.activated.connect(self.on_tray_activated)
        m = QMenu()
        self._menu_action(m, f"Show {APP_NAME}", None, self.restore_window)
        m.addSeparator()
        self._menu_action(m, "Add Torrent...", None, lambda: self.add_torrent_file())
        self._menu_action(m, "Add Magnet / URL...", None, lambda: self.add_magnet_link())
        m.addSeparator()
        self._menu_action(m, "Stop All", None, self.pause_all)
        self._menu_action(m, "Resume All", None, self.resume_all)
        self.act_tray_turtle = self._menu_action(m, "🐢 Limit speeds", None, self.toggle_turtle)
        self.act_tray_turtle.setCheckable(True)
        m.addSeparator()
        self._menu_action(m, "Exit", None, self.quit_application)
        self.tray_menu = m
        self.tray_icon.setContextMenu(m)

    def update_tray_visibility(self):
        want = self.config.get("always_show_tray", True) or not self.isVisible()
        self.tray_icon.setVisible(bool(want))

    def on_tray_activated(self, reason):
        R = QSystemTrayIcon.ActivationReason
        if reason == R.DoubleClick or (reason == R.Trigger and self.config.get("single_click_tray")):
            if self.isVisible() and not self.isMinimized() and reason == R.Trigger:
                self.hide_to_tray()
            else:
                self.restore_window()

    def restore_window(self):
        self.show()
        if self.isMinimized():
            self.showNormal()
        if self.config.get("always_activate_tray", True):
            self.raise_()
            self.activateWindow()
        self.update_tray_visibility()

    def hide_to_tray(self):
        self.tray_icon.show()
        self.hide()

    def notify(self, title, msg):
        if self.config.get("balloon_notifications", True) and QSystemTrayIcon.supportsMessages():
            if not self.tray_icon.isVisible():
                self.tray_icon.show()
            self.tray_icon.showMessage(title, msg, QSystemTrayIcon.MessageIcon.Information, 4000)

    # ------------------------------------------------------------------ theme
    def apply_theme(self):
        mode = self.config.get("theme", "System")
        dark = system_is_dark() if mode == "System" else (mode == "Dark")
        QApplication.setPalette(build_palette(dark))
        self.is_dark = dark
        self.speed_graph.update()

    def toggle_theme(self):
        self.config["theme"] = "Light" if self.is_dark else "Dark"
        self.save_config()
        self.apply_theme()

    # ------------------------------------------------------------------ IPC / args
    def on_ipc_connection(self):
        while self.ipc.hasPendingConnections():
            sock = self.ipc.nextPendingConnection()
            sock.setProperty("buf", b"")
            sock.readyRead.connect(lambda s=sock: s.setProperty("buf", bytes(s.property("buf")) + bytes(s.readAll())))
            sock.disconnected.connect(lambda s=sock: self._ipc_done(s))

    def _ipc_done(self, sock):
        try:
            args = json.loads(bytes(sock.property("buf") or b"[]").decode("utf-8") or "[]")
        except Exception:
            args = []
        sock.deleteLater()
        self.restore_window()
        self.handle_args(args)

    def handle_args(self, args):
        for a in args or []:
            if not a or a.startswith("--"):
                continue
            if a.lower().startswith("magnet:"):
                self.add_magnet_link(a)
            elif a.lower().startswith(("http://", "https://")):
                self.add_from_url(a)
            elif os.path.isfile(a):
                self.add_torrent_file(a)

    # ------------------------------------------------------------------ drag & drop
    def dragEnterEvent(self, e):
        md = e.mimeData()
        if md.hasUrls() or (md.hasText() and md.text().strip().lower().startswith(("magnet:", "http"))):
            e.acceptProposedAction()

    def dropEvent(self, e):
        md = e.mimeData()
        items = []
        if md.hasUrls():
            for u in md.urls():
                items.append(u.toLocalFile() if u.isLocalFile() else u.toString())
        elif md.hasText():
            items = md.text().split()
        self.handle_args(items)

    # ------------------------------------------------------------------ adding torrents
    def add_torrent_file(self, file_path=None, interactive=True, save_dir=None, label=""):
        if not file_path:
            paths, _ = QFileDialog.getOpenFileNames(self, "Select Torrent(s)", "", "Torrent Files (*.torrent)")
            for p in paths:
                self.add_torrent_file(p, interactive=len(paths) == 1)
            return None
        if not os.path.exists(file_path):
            return None
        try:
            info = lt.torrent_info(file_path)
        except Exception as e:
            self.log(f"Invalid torrent file {file_path}: {e}")
            if interactive:
                QMessageBox.warning(self, "Invalid torrent", f"Could not read this torrent file:\n{e}")
            return None
        params = lt.add_torrent_params()
        params.ti = info
        return self._finalize_add(params, info, info.name(), interactive, save_dir, label, src_file=file_path)

    def add_magnet_link(self, magnet=None, interactive=True, label=""):
        if not magnet:
            magnet, ok = QInputDialog.getText(self, "Add Magnet / URL", "Paste a magnet link or .torrent URL:")
            if not ok:
                return None
            magnet = magnet.strip()
        if magnet.lower().startswith(("http://", "https://")):
            return self.add_from_url(magnet, interactive, label)
        if not magnet.lower().startswith("magnet:?"):
            if interactive:
                QMessageBox.warning(self, "Invalid Link", "Please enter a valid magnet:? link or http(s) URL.")
            return None
        try:
            params = lt.parse_magnet_uri(magnet)
        except Exception as e:
            if interactive:
                QMessageBox.warning(self, "Invalid Link", str(e))
            return None
        name = getattr(params, "name", "") or "Magnet link"
        return self._finalize_add(params, None, name, interactive, None, label)

    def add_from_url(self, url, interactive=True, label=""):
        self.log(f"Downloading .torrent from {url}")
        w = UrlTorrentWorker(url)

        def done(path, err):
            self._workers.remove(w)
            if err:
                self.log(f"URL download failed: {err}")
                if interactive:
                    QMessageBox.warning(self, "Download failed", f"Could not download the torrent:\n{err}")
                return
            try:
                self.add_torrent_file(path, interactive=interactive, label=label)
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass
        w.done.connect(done)
        self._workers.append(w)
        w.start()

    def _finalize_add(self, params, ti, name, interactive, save_dir, label, src_file=None):
        c = self.config
        default_dir = save_dir or c.get("save_path") or DEFAULT_DL
        start = not c.get("dont_start_auto", False)
        seq = False
        first_last = False
        need_dialog = interactive and save_dir is None and (
            c.get("ask_save_dir") or not c.get("use_default_save_path", True) or not os.path.isdir(default_dir))
        if need_dialog:
            dlg = AddTorrentDialog(self, ti, name, default_dir, c.get("labels", []), start, c.get("recent_folders", []))
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return None
            v = dlg.values()
            default_dir, label, start, seq = v["save_path"] or default_dir, v["label"], v["start"], v["sequential"]
            first_last = v["first_last"]
            c["recent_folders"] = push_recent(c.get("recent_folders", []), default_dir, keep=15)
            if v["priorities"] is not None:
                params.file_priorities = v["priorities"]
        try:
            os.makedirs(default_dir, exist_ok=True)
        except OSError as e:
            if interactive:
                QMessageBox.warning(self, "Folder error", f"Cannot use folder {default_dir}:\n{e}")
            return None
        params.save_path = default_dir
        if c.get("preallocate"):
            params.storage_mode = lt.storage_mode_t.storage_mode_allocate
        params.max_connections = int(c.get("max_peers_per_torrent", 100))
        params.max_uploads = int(c.get("upload_slots", 8))
        if not start:
            params.flags |= lt.torrent_flags.paused
            params.flags &= ~lt.torrent_flags.auto_managed
        if seq:
            params.flags |= lt.torrent_flags.sequential_download

        new_trackers = list(getattr(params, "trackers", []) or [])
        before = set(self.handle_by_ih)
        try:
            h = self.ses.add_torrent(params)
        except Exception as e:
            if "duplicate" in str(e).lower():        # libtorrent 2.0 raises, 2.1 returns the existing torrent
                self.log(f"Already in the list: {name}")
                if interactive:
                    QMessageBox.information(self, "Already added", f"'{name}' is already in your list.")
                return None
            self.log(f"Could not add {name}: {e}")
            if interactive:
                QMessageBox.warning(self, "Add torrent", f"Could not add torrent:\n{e}")
            return None
        ih = ih_of(h)
        if ih in before:
            have = {t["url"] for t in h.trackers()}
            added = [u for u in new_trackers if u not in have]
            for u in added:
                h.add_tracker({"url": u, "tier": len(have)})
            msg = f"'{name}' is already in your list." + (f" Added {len(added)} new tracker(s) to it." if added else "")
            self.log(msg)
            if interactive:
                QMessageBox.information(self, "Already added", msg)
            return h
        self._register_handle(h)
        if first_last:
            self.set_first_last([h], True)
        if label:
            if label not in c.setdefault("labels", []):
                c["labels"].append(label)
                self.rebuild_sidebar_labels()
            self.torrent_labels[ih] = label

        if src_file and c.get("store_torrents_enabled"):
            store = c.get("store_torrents_path", "")
            if store:
                try:
                    os.makedirs(store, exist_ok=True)
                    dest = os.path.join(store, os.path.basename(src_file))
                    if os.path.abspath(dest) != os.path.abspath(src_file):
                        shutil.copy2(src_file, dest)
                    self.stored_torrents[ih] = dest
                except Exception as e:
                    self.log(f"Could not store .torrent copy: {e}")
        self.apply_incomplete_ext(h)
        request_resume(h)
        self.save_config()
        self.log(f"Added: {name}")
        if interactive and c.get("activate_on_add", True):
            self.restore_window()
        self.refresh()
        return h

    def _register_handle(self, h):
        ih = ih_of(h)
        if ih in self.handle_by_ih:
            return
        self.handles.append(h)
        self.handle_by_ih[ih] = h
        self.apply_torrent_settings(h)

    def restore_saved_torrents(self):
        dirs = [STATE_DIR]
        if os.path.isdir(LEGACY_STATE) and not os.listdir(STATE_DIR):
            dirs.append(LEGACY_STATE)
        n = 0
        for d in dirs:
            for fname in os.listdir(d):
                if not fname.endswith(".fastresume"):
                    continue
                try:
                    with open(os.path.join(d, fname), "rb") as f:
                        params = lt.read_resume_data(f.read())
                    self._register_handle(self.ses.add_torrent(params))
                    n += 1
                except Exception as e:
                    self.log(f"Could not restore {fname}: {e}")
        if n:
            self.log(f"Restored {n} torrent(s).")

    # ------------------------------------------------------------------ incomplete extension
    def apply_incomplete_ext(self, h):
        if not self.config.get("append_incomplete_ext") or not h.is_valid() or not h.has_metadata():
            return
        s = h.status()
        if s.is_seeding or s.is_finished:
            return
        fs = h.torrent_file().files()
        for i in range(fs.num_files()):
            p = fs.file_path(i)
            if not p.endswith(INCOMPLETE_EXT):
                h.rename_file(i, p + INCOMPLETE_EXT)

    def strip_incomplete_ext(self, h, only_index=None, only_complete=False):
        if not h.is_valid() or not h.has_metadata():
            return
        fs = h.torrent_file().files()
        progress = h.file_progress() if only_complete else None
        for i in range(fs.num_files()):
            if only_index is not None and i != only_index:
                continue
            if progress is not None and progress[i] < fs.file_size(i):
                continue                        # skipped / unfinished file keeps its .!st name
            p = fs.file_path(i)
            if p.endswith(INCOMPLETE_EXT):
                h.rename_file(i, p[:-len(INCOMPLETE_EXT)])

    # ------------------------------------------------------------------ selection helpers
    def selected_handles(self):
        out = []
        for idx in self.table.selectionModel().selectedRows():
            it = self.table.item(idx.row(), 1)
            if it:
                h = self.handle_by_ih.get(it.data(Qt.ItemDataRole.UserRole))
                if h is not None and h.is_valid():
                    out.append(h)
        return out

    def get_selected_handle(self):
        hs = self.selected_handles()
        return hs[0] if hs else None

    # ------------------------------------------------------------------ actions
    def set_state_selected(self, pause=True, force=False, hs=None):
        for h in (self.selected_handles() if hs is None else hs):
            ih = ih_of(h)
            if pause:
                h.unset_flags(lt.torrent_flags.auto_managed)
                h.pause()
            else:
                if ih in self.cap_paused:
                    self.cap_paused.remove(ih)
                if force:
                    h.unset_flags(lt.torrent_flags.auto_managed)
                else:
                    h.set_flags(lt.torrent_flags.auto_managed)
                h.resume()
        self.refresh()

    def pause_all(self):
        for h in self.handles:
            h.unset_flags(lt.torrent_flags.auto_managed)
            h.pause()
        self.refresh()

    def resume_all(self):
        self.cap_paused = []
        for h in self.handles:
            h.set_flags(lt.torrent_flags.auto_managed)
            h.resume()
        self.refresh()

    def toggle_turtle(self):
        self.alt_speed_manual = not self.alt_speed_manual
        self.apply_rate_limits()
        self.log("Speed limiter " + ("ON" if self.alt_speed_manual else "OFF"))

    def move_queue(self, where):
        for h in self.selected_handles():
            try:
                {"up": h.queue_position_up, "down": h.queue_position_down,
                 "top": h.queue_position_top, "bottom": h.queue_position_bottom}[where]()
            except Exception:
                pass
        self.refresh()

    def remove_selected(self, delete_data=False, hs=None, confirm=True):
        hs = self.selected_handles() if hs is None else hs
        if not hs:
            return
        if confirm and (self.config.get("confirm_delete_torrent", True) or delete_data):
            what = f"{len(hs)} torrents" if len(hs) > 1 else f"'{hs[0].status().name}'"
            msg = (f"Delete {what} AND all downloaded files from disk?" if delete_data
                   else f"Remove {what} from the list? (files stay on disk)")
            if QMessageBox.question(self, "Confirm Removal", msg) != QMessageBox.StandardButton.Yes:
                return
        for h in hs:
            ih = ih_of(h)
            name = h.status().name
            if h in self.handles:
                self.handles.remove(h)
            self.handle_by_ih.pop(ih, None)
            self._last_totals.pop(ih, None)
            self.torrent_labels.pop(ih, None)
            self.finished_set.discard(ih)
            self.goal_done.discard(ih)
            self.stored_torrents.pop(ih, None)
            try:
                os.remove(os.path.join(STATE_DIR, f"{ih}.fastresume"))
            except OSError:
                pass
            self.first_last.discard(ih)
            self.torrent_bandwidth.pop(ih, None)
            self.user_limits.pop(ih, None)
            self.bw_managed.discard(ih)
            flag = getattr(lt.session, "delete_files", None) or getattr(lt.options_t, "delete_files", 1)
            self.ses.remove_torrent(h, int(flag) if delete_data else 0)
            self.log(f"Removed{' with data' if delete_data else ''}: {name}")
        self.save_config()
        self.table.clearSelection()
        self.refresh()

    def toggle_sequential(self, state):
        on = state == Qt.CheckState.Checked.value
        for h in self.selected_handles():
            if on:
                h.set_flags(lt.torrent_flags.sequential_download)
            else:
                h.unset_flags(lt.torrent_flags.sequential_download)

    def move_data_selected(self):
        hs = self.selected_handles()
        if not hs:
            return
        d = QFileDialog.getExistingDirectory(self, "Move data to", hs[0].status().save_path)
        if d:
            for h in hs:
                h.move_storage(d)
                self.log(f"Moving data of {h.status().name} to {d}")

    def set_limits_selected(self):
        hs = self.selected_handles()
        if not hs:
            return
        cur_d = max(hs[0].download_limit(), 0) // 1024
        cur_u = max(hs[0].upload_limit(), 0) // 1024
        d, ok = QInputDialog.getInt(self, "Download limit", "Download limit for selected (kB/s, 0 = unlimited):", cur_d, 0, 10000000)
        if not ok:
            return
        u, ok = QInputDialog.getInt(self, "Upload limit", "Upload limit for selected (kB/s, 0 = unlimited):", cur_u, 0, 10000000)
        if not ok:
            return
        for h in hs:
            h.set_download_limit(d * 1024 if d else -1)
            h.set_upload_limit(u * 1024 if u else -1)
            if d or u:
                self.user_limits[ih_of(h)] = [d * 1024, u * 1024]
            else:
                self.user_limits.pop(ih_of(h), None)
            request_resume(h)
        self.save_config()

    def reannounce_selected(self):
        for h in self.selected_handles():
            h.force_reannounce()
            try:
                h.force_dht_announce()
            except Exception:
                pass

    def on_torrent_double_clicked(self):
        h = self.get_selected_handle()
        if not h:
            return
        s = h.status()
        key = "dbl_click_seeding" if s.progress >= 1.0 else "dbl_click_downloading"
        action = self.config.get(key, "Show Properties")
        if action == "Open Folder":
            self.open_folder(h)
        elif action == "Start/Stop":
            self.set_state_selected(pause=not bool(s.flags & lt.torrent_flags.paused))
        elif action == "Play Media":
            self.play_largest_file()
        else:
            self.tabs.setCurrentWidget(self.general_text)

    def open_folder(self, h):
        s = h.status()
        path = os.path.join(s.save_path, s.name) if s.name else s.save_path
        if not os.path.isdir(path):
            path = s.save_path
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def show_torrent_context_menu(self, pos):
        hs = self.selected_handles()
        if not hs:
            return
        h = hs[0]
        m = QMenu(self)
        self._menu_action(m, "Open Containing Folder", None, lambda: self.open_folder(h))
        self._menu_action(m, "Stream (buffer, then play)", None, self.play_largest_file)
        self._menu_action(m, "Convert for Phone / TV / MP3...", None, self.convert_largest_file)
        self._menu_action(m, "Scan with Microsoft Defender", None, self.scan_selected)
        m.addSeparator()
        self._menu_action(m, "Start", None, lambda: self.set_state_selected(False))
        self._menu_action(m, "Force Start", None, lambda: self.set_state_selected(False, force=True))
        self._menu_action(m, "Stop", None, lambda: self.set_state_selected(True))
        m.addSeparator()
        q = m.addMenu("Priority (queue order)")
        for text, where in (("Highest - move to top", "top"), ("Higher - move up", "up"),
                            ("Lower - move down", "down"), ("Lowest - move to bottom", "bottom")):
            self._menu_action(q, text, None, lambda _=False, w=where: self.move_queue(w))
        q.addSeparator()
        self._menu_action(q, "Force start (ignore the queue)", None, lambda: self.set_state_selected(False, force=True))
        lm = m.addMenu("Label")
        self._menu_action(lm, "(None)", None, lambda: self.assign_label(hs, ""))
        lm.addSeparator()
        for lbl in self.config.get("labels", []):
            self._menu_action(lm, lbl, None, lambda _=False, l=lbl: self.assign_label(hs, l))
        lm.addSeparator()
        self._menu_action(lm, "New Label...", None, lambda: self.create_and_assign_label(hs))
        bm = m.addMenu("Bandwidth Priority")
        cur = {self.torrent_bandwidth.get(ih_of(x), "Normal") for x in hs}
        for lvl in ("High", "Normal", "Low"):
            a = self._menu_action(bm, lvl, None, lambda _=False, v=lvl: self.set_bandwidth_priority(hs, v))
            a.setCheckable(True)
            a.setChecked(cur == {lvl})
        bm.addSeparator()
        bm.addAction("Shares the speed limit 3 : 2 : 1 when a limit is on").setEnabled(False)
        self._menu_action(m, "Bandwidth Limits...", None, self.set_limits_selected)
        self._menu_action(m, "Move Data To...", None, self.move_data_selected)
        m.addSeparator()
        fl_on = all(ih_of(x) in self.first_last for x in hs)
        a = self._menu_action(m, "Download First && Last Pieces First", None,
                              lambda: self.set_first_last(hs, not fl_on))
        a.setCheckable(True)
        a.setChecked(fl_on)
        ss_flag = getattr(lt.torrent_flags, "super_seeding", None)
        if ss_flag is not None:
            ss_on = all(bool(x.status().flags & ss_flag) for x in hs)
            a = self._menu_action(m, "Super Seeding (when you are the first seeder)", None,
                                  lambda: self.set_super_seeding(hs, not ss_on))
            a.setCheckable(True)
            a.setChecked(ss_on)
        m.addSeparator()
        self._menu_action(m, "Force Re-check", None, lambda: [x.force_recheck() for x in hs])
        self._menu_action(m, "Force Re-announce", None, self.reannounce_selected)
        self._menu_action(m, "Copy Magnet URI", None,
                          lambda: self._copy_quiet("\n".join(lt.make_magnet_uri(x) for x in hs)))
        self._menu_action(m, "Copy Info Hash", None, lambda: self._copy_quiet("\n".join(ih_of(x) for x in hs)))
        self._menu_action(m, "Select All", "Ctrl+A", self.select_all)
        m.addSeparator()
        self._menu_action(m, "Remove", None, lambda: self.remove_selected(False))
        self._menu_action(m, "Remove And Delete Data", None, lambda: self.remove_selected(True))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def _copy_quiet(self, text):
        self._last_clip = text.strip()          # don't offer to re-add what we copied ourselves
        QApplication.clipboard().setText(text)

    def assign_label(self, hs, label_name):
        for h in hs:
            ih = ih_of(h)
            if label_name:
                self.torrent_labels[ih] = label_name
            else:
                self.torrent_labels.pop(ih, None)
        self.save_config()
        self.refresh()

    def create_and_assign_label(self, hs):
        lbl, ok = QInputDialog.getText(self, "New Label", "Enter label name:")
        if ok and lbl.strip():
            lbl = lbl.strip()
            if lbl not in self.config["labels"]:
                self.config["labels"].append(lbl)
                self.rebuild_sidebar_labels()
            self.assign_label(hs, lbl)

    # ------------------------------------------------------------------ priority / pieces / misc
    def select_all(self):
        if self.table.hasFocus() or not QApplication.focusWidget() or not isinstance(
                QApplication.focusWidget(), (QLineEdit, QPlainTextEdit, QTextEdit)):
            self.table.selectAll()
        else:
            QApplication.focusWidget().selectAll()

    def set_first_last(self, hs, on):
        """Downloads the first and last pieces of every wanted file first (quick preview)."""
        for h in hs:
            ih = ih_of(h)
            if on:
                self.first_last.add(ih)
            else:
                self.first_last.discard(ih)
            if not h.has_metadata():
                continue                     # done again when the metadata arrives
            ti = h.torrent_file()
            fs = ti.files()
            plen = ti.piece_length()
            fprios = h.file_priorities()
            pp = list(h.get_piece_priorities())
            for i in range(fs.num_files()):
                size = fs.file_size(i)
                if size <= 0 or (i < len(fprios) and fprios[i] == 0):
                    continue
                first = fs.file_offset(i) // plen
                last = (fs.file_offset(i) + size - 1) // plen
                for piece in {first, last}:
                    if piece < len(pp):
                        pp[piece] = 7 if on else max(fprios[i] if i < len(fprios) else 4, 1)
            h.prioritize_pieces(pp)
        self.save_config()

    def set_super_seeding(self, hs, on):
        flag = getattr(lt.torrent_flags, "super_seeding", None)
        if flag is None:
            return
        for h in hs:
            if on:
                h.set_flags(flag)
            else:
                h.unset_flags(flag)

    def set_when_done(self, name):
        self.config["when_done_action"] = name
        self.save_config()
        self.sync_when_done_menu()
        if name != "Nothing":
            self.log(f"When all downloads finish: {name}")

    def sync_when_done_menu(self):
        cur = self.config.get("when_done_action", "Nothing")
        for n, a in getattr(self, "when_done_actions", {}).items():
            a.setChecked(n == cur)

    def check_all_done(self, any_downloading):
        """Runs the 'when all downloads finish' action once the last download has finished."""
        action = self.config.get("when_done_action", "Nothing")
        was = self._was_downloading
        self._was_downloading = any_downloading
        if action == "Nothing" or any_downloading or not was or self._done_dialog is not None:
            return
        self.log(f"All downloads finished - {action} in 30 seconds unless cancelled.")
        dlg = QMessageBox(QMessageBox.Icon.Information, APP_NAME,
                          f"All downloads are finished.\n{action} in 30 seconds.",
                          QMessageBox.StandardButton.Cancel, self)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        self._done_dialog = dlg
        left = [30]
        t = QTimer(dlg)

        def step():
            left[0] -= 1
            dlg.setText(f"All downloads are finished.\n{action} in {left[0]} seconds.")
            if left[0] <= 0:
                t.stop()
                dlg.done(0)
                self._done_dialog = None
                self.set_when_done("Nothing")
                self.run_when_done(action)

        def cancelled(_=None):
            if t.isActive():
                t.stop()
                self._done_dialog = None
                self.log("Cancelled: " + action)
        t.timeout.connect(step)
        dlg.rejected.connect(cancelled)
        t.start(1000)
        self.restore_window()
        dlg.show()

    def run_when_done(self, action):
        self.log(f"Running: {action}")
        if action == "Exit STorrent":
            self.shutdown()
            QApplication.instance().quit()
            return
        if not IS_WIN:
            return
        self.shutdown()                         # save everything first
        flags = 0x08000000
        try:
            if action == "Shut down":
                subprocess.Popen(["shutdown", "/s", "/t", "5"], creationflags=flags)
            elif action == "Sleep":
                ctypes.windll.powrprof.SetSuspendState(False, False, False)
            elif action == "Hibernate":
                subprocess.Popen(["shutdown", "/h"], creationflags=flags)
        except Exception as e:
            self.log(f"Could not run {action}: {e}")
        QApplication.instance().quit()

    def show_header_menu(self, pos):
        hdr = self.table.horizontalHeader()
        m = QMenu(self)
        for col in range(1, self.table.columnCount()):
            name = self.table.horizontalHeaderItem(col).text()
            a = QAction(name, m)
            a.setCheckable(True)
            a.setChecked(not hdr.isSectionHidden(col))
            a.toggled.connect(lambda on, c=col: (hdr.setSectionHidden(c, not on), self.save_config()))
            m.addAction(a)
        m.addSeparator()
        m.addAction("Reset columns", self.reset_header)
        m.exec(hdr.mapToGlobal(pos))

    def reset_header(self):
        hdr = self.table.horizontalHeader()
        for col in range(self.table.columnCount()):
            hdr.setSectionHidden(col, False)
            hdr.moveSection(hdr.visualIndex(col), col)
        self.save_config()

    def _restore_header(self):
        from PyQt6.QtCore import QByteArray
        st = self.config.get("table_header_state", "")
        if st:
            try:
                self.table.horizontalHeader().restoreState(QByteArray.fromBase64(st.encode("ascii")))
            except Exception:
                pass

    def on_clipboard_changed(self):
        if not self.config.get("watch_clipboard"):
            return
        try:
            text = QApplication.clipboard().text().strip()
        except Exception:
            return
        if not text.lower().startswith("magnet:?") or text == self._last_clip or "\n" in text:
            return
        self._last_clip = text
        known = {lt.make_magnet_uri(h).split("&")[0].lower() for h in self.handles if h.is_valid()}
        if text.split("&")[0].lower() in known:
            return
        if QMessageBox.question(self, APP_NAME, "You copied a magnet link. Add it to STorrent?") \
                == QMessageBox.StandardButton.Yes:
            self.add_magnet_link(text)

    def update_port_label(self):
        try:
            incoming = self.ses.status().has_incoming_connections
        except Exception:
            incoming = None
        port = self.ses.listen_port() if hasattr(self.ses, "listen_port") else self.config.get("listen_port")
        if self._listen_ok is False:
            text, color = f"● Port {port}: cannot listen (check VPN / interface)", "#d9534f"
        elif incoming:
            text, color = f"● Port {port}: open", "#2e9f4b"
        else:
            text, color = f"● Port {port}: not reachable from outside", "#e08a00"
        self.port_label.setText(text)
        self.port_label.setStyleSheet(f"color: {color};")

    # ------------------------------------------------------------------ files / playback
    def show_file_context_menu(self, pos):
        m = QMenu(self)
        self._menu_action(m, "Stream / Play File", None, self.play_selected_file)
        self._menu_action(m, "Open Containing Folder", None, self.open_selected_file_folder)
        self._menu_action(m, "Convert for Phone / TV / MP3...", None, self.convert_selected_file)
        m.addSeparator()
        self._menu_action(m, "Don't Download (Skip)", None, lambda: self.set_file_priority(0))
        if self.config.get("fine_priorities"):
            self._menu_action(m, "Low Priority", None, lambda: self.set_file_priority(1))
        self._menu_action(m, "Normal Priority", None, lambda: self.set_file_priority(4))
        if self.config.get("fine_priorities"):
            self._menu_action(m, "Higher Priority", None, lambda: self.set_file_priority(6))
        self._menu_action(m, "High Priority", None, lambda: self.set_file_priority(7))
        m.exec(self.files_table.viewport().mapToGlobal(pos))

    def _file_path(self, h, idx):
        return os.path.join(h.status().save_path, h.torrent_file().files().file_path(idx))

    def _open_media(self, h, idx=None):
        """Stream a file: if it is already complete play it now, else show the buffer bar first."""
        if idx is not None and h.has_metadata():
            try:
                if h.file_progress()[idx] >= h.torrent_file().files().file_size(idx):
                    self.play_path_now(h, idx)
                    return
            except Exception:
                pass
        dlg = StreamDialog(self, h, idx)
        self._stream_dialog = dlg
        dlg.show()

    def play_path_now(self, h, idx):
        path = self._file_path(h, idx)
        if path.endswith(INCOMPLETE_EXT):
            self.strip_incomplete_ext(h, idx)
            path = path[:-len(INCOMPLETE_EXT)]
        if not os.path.exists(path):
            QMessageBox.information(self, "Stream", "No data has arrived for this file yet. Try again in a moment.")
            return
        self.open_media_path(path)

    def open_media_path(self, path):
        if HAS_PLAYER and self.config.get("builtin_player", True):
            try:
                pw = PlayerWindow(path, on_fallback=self.open_external)
                self.players = [p for p in getattr(self, "players", []) if p.isVisible()] + [pw]
                pw.show()
                return
            except Exception as e:
                self.log(f"Built-in player failed, using the default player: {e}")
        self.open_external(path)

    def open_converter(self, h, idx):
        if idx is None:
            return
        try:
            complete = h.file_progress()[idx] >= h.torrent_file().files().file_size(idx)
        except Exception:
            complete = False
        path = self._file_path(h, idx)
        if path.endswith(INCOMPLETE_EXT):
            path = path[:-len(INCOMPLETE_EXT)]
        if not complete or not os.path.exists(path):
            QMessageBox.information(self, "Convert", "This file has not finished downloading yet. "
                                    "Convert it when it is complete.")
            return
        ConvertDialog(self, path).show()

    def convert_selected_file(self):
        h = self.get_selected_handle()
        rows = self.files_table.selectionModel().selectedRows()
        if h and h.has_metadata() and rows:
            self.open_converter(h, rows[0].row())

    def convert_largest_file(self):
        h = self.get_selected_handle()
        if h and h.has_metadata():
            self.open_converter(h, pick_stream_file(h.torrent_file().files()))

    def open_external(self, path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def play_selected_file(self):
        h = self.get_selected_handle()
        rows = self.files_table.selectionModel().selectedRows()
        if h and h.has_metadata() and rows:
            self._open_media(h, rows[0].row())

    def open_selected_file_folder(self):
        h = self.get_selected_handle()
        rows = self.files_table.selectionModel().selectedRows()
        if h and h.has_metadata() and rows:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(self._file_path(h, rows[0].row()))))

    def play_largest_file(self):
        h = self.get_selected_handle()
        if not h:
            QMessageBox.information(self, "Stream", "Select a torrent first.")
            return
        self._open_media(h, pick_stream_file(h.torrent_file().files()) if h.has_metadata() else None)

    def set_file_priority(self, level):
        h = self.get_selected_handle()
        if not h or not h.has_metadata():
            return
        rows = {i.row() for i in self.files_table.selectedIndexes()}
        prios = h.file_priorities()
        for r in rows:
            if r < len(prios):
                prios[r] = level
        h.prioritize_files(prios)
        self.update_inspector(h)

    # ------------------------------------------------------------------ trackers
    def add_tracker(self):
        h = self.get_selected_handle()
        if not h:
            return
        url, ok = QInputDialog.getText(self, "Add tracker", "Tracker announce URL:")
        if ok and url.strip():
            h.add_tracker({"url": url.strip(), "tier": len(h.trackers())})
            request_resume(h)
            self.update_inspector(h)

    def remove_tracker(self):
        h = self.get_selected_handle()
        rows = {i.row() for i in self.trackers_table.selectedIndexes()}
        if not h or not rows:
            return
        urls = {self.trackers_table.item(r, 0).text() for r in rows}
        if self.config.get("confirm_delete_tracker", True):
            if QMessageBox.question(self, "Remove tracker", f"Remove {len(urls)} tracker(s)?") != QMessageBox.StandardButton.Yes:
                return
        keep = [{"url": t["url"], "tier": t["tier"]} for t in h.trackers() if t["url"] not in urls]
        h.replace_trackers(keep)
        request_resume(h)
        self.update_inspector(h)

    # ------------------------------------------------------------------ RSS
    def fetch_rss_feeds(self, silent=False):
        feeds = self.config.get("rss_feeds", [])
        if not feeds:
            if not silent:
                QMessageBox.information(self, "No RSS Feeds", "Add RSS feed URLs in Options › Preferences › RSS Feeds first.")
            return
        if any(isinstance(w, RssWorker) for w in self._workers):
            return
        w = RssWorker(feeds)
        w.done.connect(lambda items, w=w: self.on_rss_done(items, w))
        self._workers.append(w)
        self._last_rss = time.time()
        w.start()

    def on_rss_done(self, items, worker):
        if worker in self._workers:
            self._workers.remove(worker)
        self.rss_table.setRowCount(len(items))
        for r, it in enumerate(items):
            set_cell(self.rss_table, r, 0, it["title"])
            set_cell(self.rss_table, r, 1, it["feed"])
            set_cell(self.rss_table, r, 2, it["link"])
        if not self.config.get("rss_auto_download"):
            return
        filters = []
        for f in self.config.get("rss_filters", []):
            try:
                filters.append(re.compile(f, re.I))
            except re.error:
                filters.append(re.compile(re.escape(f), re.I))
        for it in items:
            link = it.get("link", "")
            if it.get("error") or not link or link in self.rss_seen:
                continue
            if any(f.search(it["title"]) for f in filters):
                self.rss_seen.append(link)
                self.log(f"RSS auto-download: {it['title']}")
                self.add_magnet_link(link, interactive=False)
        self.save_config()

    def download_rss_item(self):
        rows = self.rss_table.selectionModel().selectedRows()
        if not rows:
            return
        link = self.rss_table.item(rows[0].row(), 2).text()
        if link:
            self.add_magnet_link(link)

    # ------------------------------------------------------------------ sidebar / search
    def on_sidebar_clicked(self, item, _col):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        if data[0] == "feeds":
            self.tabs.setCurrentWidget(self.rss_tab)
            return
        self.current_filter = tuple(data)
        self.refresh()

    def on_search_changed(self, text):
        self.search_query = text.strip().lower()
        self.refresh()

    # ------------------------------------------------------------------ inspector
    def on_selection_changed(self):
        try:
            h = self.get_selected_handle()
            if h:
                s = h.status()
                self.chk_sequential.blockSignals(True)
                self.chk_sequential.setChecked(bool(s.flags & lt.torrent_flags.sequential_download))
                self.chk_sequential.blockSignals(False)
                self.update_inspector(h, full=True)
        except Exception as e:
            self.log(f"Could not show torrent details: {e}")

    def update_inspector(self, h, full=False):
        if not h.is_valid():
            return
        s = h.status()
        current = self.tabs.currentWidget()
        if full or current is self.general_text:
            err = error_text(s)
            added = datetime.datetime.fromtimestamp(s.added_time).strftime("%Y-%m-%d %H:%M") if s.added_time else "-"
            done = datetime.datetime.fromtimestamp(s.completed_time).strftime("%Y-%m-%d %H:%M") if s.completed_time else "-"
            lines = [
                f"Name: {s.name}",
                f"Save As: {s.save_path}",
                f"Total Size: {fmt_bytes(s.total_wanted)}   |   Hash: {ih_of(h)}",
                f"Downloaded: {fmt_bytes(s.all_time_download)}   |   Uploaded: {fmt_bytes(s.all_time_upload)}   |   Ratio: {share_ratio(s):.3f}",
                f"Pieces: {s.num_pieces}   |   Seeds: {s.num_seeds} ({s.list_seeds})   |   Peers: {s.num_peers} ({s.list_peers})   |   Availability: {s.distributed_copies:.2f}",
                f"Added: {added}   |   Completed: {done}   |   Seeding time: {int(seeding_seconds(s) // 60)} min",
                f"Limits: down {fmt_speed(max(h.download_limit(), 0)) if h.download_limit() > 0 else '∞'}, up {fmt_speed(h.upload_limit()) if h.upload_limit() > 0 else '∞'}",
                f"Sequential Streaming: {'Enabled' if (s.flags & lt.torrent_flags.sequential_download) else 'Disabled'}",
            ]
            if err:
                lines.append(f"ERROR: {err}")
            text = "\n".join(lines)
            if self.general_text.toPlainText() != text:
                self.general_text.setPlainText(text)

        if (full or current is self.files_table) and h.has_metadata():
            fs = h.torrent_file().files()
            progress = h.file_progress()
            prios = h.file_priorities()
            n = fs.num_files()
            if self.files_table.rowCount() != n:
                self.files_table.setRowCount(n)
            names = {0: "Skip", 1: "Low", 2: "Low", 3: "Normal", 4: "Normal", 5: "Normal", 6: "Higher", 7: "High"}
            for i in range(n):
                fpath = fs.file_path(i)
                size = fs.file_size(i)
                frac = (progress[i] / size) if size > 0 else 1.0
                set_cell(self.files_table, i, 0, fpath)
                set_cell(self.files_table, i, 1, fmt_bytes(size))
                set_cell(self.files_table, i, 2, "", float(frac))
                set_cell(self.files_table, i, 3, names.get(prios[i], str(prios[i])))
                set_cell(self.files_table, i, 4, "Yes" if fpath.lower().replace(INCOMPLETE_EXT, "").endswith(MEDIA_EXTS) else "No")
        elif full and not h.has_metadata():
            self.files_table.setRowCount(0)

        if full or current is self.peers_table:
            peers = h.get_peer_info()
            self.peers_table.setRowCount(len(peers))
            for i, p in enumerate(peers):
                client = p.client.decode('utf-8', 'ignore') if isinstance(p.client, bytes) else str(p.client)
                set_cell(self.peers_table, i, 0, fmt_peer(p.ip))
                set_cell(self.peers_table, i, 1, client)
                set_cell(self.peers_table, i, 2, f"{p.progress * 100:.1f}%")
                set_cell(self.peers_table, i, 3, fmt_speed(p.down_speed))
                set_cell(self.peers_table, i, 4, fmt_speed(p.up_speed))
                flags = []
                if p.flags & PF_SEED:
                    flags.append("seed")
                if p.flags & PF_UTP:
                    flags.append("uTP")
                if p.flags & PF_ENC:
                    flags.append("enc")
                set_cell(self.peers_table, i, 5, " ".join(flags))
                set_cell(self.peers_table, i, 6, country_of(p.ip[0] if isinstance(p.ip, tuple) else p.ip))

        if full or current is self.trackers_table.parent():
            trs = h.trackers()
            self.trackers_table.setRowCount(len(trs))
            for i, t in enumerate(trs):
                msg = ""
                for ep in t.get("endpoints", []) or []:
                    infos = ep.get("info_hashes") or [ep]
                    for inf in infos:
                        if inf.get("message"):
                            msg = inf["message"]
                        elif inf.get("fails"):
                            msg = f"failed ({inf['fails']}x)"
                        elif inf.get("updating"):
                            msg = "updating..."
                        elif not msg:
                            msg = "working" if inf.get("verified", True) else ""
                set_cell(self.trackers_table, i, 0, t["url"])
                set_cell(self.trackers_table, i, 1, str(t["tier"]))
                set_cell(self.trackers_table, i, 2, msg)

    # ------------------------------------------------------------------ periodic work
    def on_tick(self):
        if self._shutting_down:
            return
        self._tick += 1
        try:
            self.process_alerts()
            self.refresh(tick=True)
            if self.webui is not None:
                self.run_web_actions()
                self.webui.snapshot = self.web_snapshot()
            if self._tick % 5 == 0:
                self.watch_folder()
                self.check_vpn()
                self.allocate_bandwidth()
            if self._tick % 30 == 0:
                self.apply_rate_limits()
                self.check_cap_period()
            if self._tick % 60 == 0:
                for h in self.handles:
                    try:
                        if h.need_save_resume_data():
                            request_resume(h)
                    except Exception:
                        pass
                self.save_config()
            mins = max(5, int(self.config.get("rss_refresh_min", 30)))
            if self.config.get("rss_feeds") and time.time() - getattr(self, "_last_rss", 0) > mins * 60:
                self.fetch_rss_feeds(silent=True)
        except Exception as e:
            self.log(f"Internal error: {e}")

    def check_vpn(self, ifaces=None):
        """VPN kill switch: pause the whole session while the bound interface is missing."""
        want = self.config.get("bind_interface", "").strip()
        active = bool(want) and self.config.get("vpn_kill_switch", True)
        present = interface_present(want, local_interfaces() if ifaces is None else ifaces) if active else True
        down = present is False
        if down and not self.vpn_down:
            self.vpn_down = True
            self.ses.pause()
            self.vpn_label.show()
            self.log(f"VPN kill switch: '{want}' is gone - all transfers stopped")
            self.notify("VPN is down", "All transfers are stopped until it is back.")
        elif not down and self.vpn_down:
            self.vpn_down = False
            self.vpn_label.hide()
            self.apply_session_settings()        # bind again to the interface
            self.ses.resume()
            self.log("VPN kill switch: interface is back - transfers resumed")

    # ------------------------------------------------------------------ bandwidth priority
    def set_bandwidth_priority(self, hs, level):
        for h in hs:
            if level == "Normal":
                self.torrent_bandwidth.pop(ih_of(h), None)
            else:
                self.torrent_bandwidth[ih_of(h)] = level
        self.save_config()
        self.allocate_bandwidth()
        self.refresh()

    def current_global_limits(self):
        c = self.config
        if self.alt_speed_manual or self.schedule_active():
            return int(c.get("scheduler_dl_kbps", 500)) * 1024, int(c.get("scheduler_ul_kbps", 100)) * 1024
        return int(c.get("max_dl_kbps", 0)) * 1024, int(c.get("max_ul_kbps", 0)) * 1024

    def allocate_bandwidth(self):
        """High/Normal/Low: only while a global limit is on and some torrent is not Normal."""
        g_dl, g_ul = self.current_global_limits()
        down, up = {}, {}
        hmap = {}
        if self.torrent_bandwidth and (g_dl or g_ul):
            for h in self.handles:
                try:
                    if not h.is_valid():
                        continue
                    s = h.status()
                    if s.flags & lt.torrent_flags.paused:
                        continue
                    ih = ih_of(h)
                    hmap[ih] = h
                    w = BANDWIDTH_WEIGHTS.get(self.torrent_bandwidth.get(ih, "Normal"), 2)
                    if not (s.progress >= 1.0 or s.is_seeding):
                        down[ih] = (w, s.download_payload_rate)
                    up[ih] = (w, s.upload_payload_rate)
                except Exception:
                    continue
        dl_lim = split_limit(g_dl, down) if len(down) > 1 else {}
        ul_lim = split_limit(g_ul, up) if len(up) > 1 else {}
        managed = set(dl_lim) | set(ul_lim)
        for ih in self.bw_managed - managed:             # back to the user's own limits
            h = self.handle_by_ih.get(ih)
            if h is not None and h.is_valid():
                ud, uu = self.user_limits.get(ih, [0, 0])
                h.set_download_limit(ud or -1)
                h.set_upload_limit(uu or -1)
        for ih in managed:
            h = hmap[ih]
            ud, uu = self.user_limits.get(ih, [0, 0])
            if ih in dl_lim:
                h.set_download_limit(min(dl_lim[ih], ud) if ud else dl_lim[ih])
            if ih in ul_lim:
                h.set_upload_limit(min(ul_lim[ih], uu) if uu else ul_lim[ih])
        self.bw_managed = managed

    # ------------------------------------------------------------------ remote control
    def update_webui(self):
        """Start, restart or stop the remote control server to match the settings."""
        c = self.config
        want = (c.get("webui_port"), c.get("webui_user"), c.get("webui_pass_hash"), c.get("webui_lan_only")) \
            if c.get("webui_enabled") else None
        if want == getattr(self, "_webui_conf", None) and (self.webui is not None) == (want is not None):
            return
        if self.webui is not None:
            self.webui.stop()
            self.webui = None
        self._webui_conf = want
        if want is None:
            return
        if not c.get("webui_pass_hash"):
            self.log("Remote control: set a password in Preferences > Remote Control first")
        try:
            self.webui = WebRemote(c.get("webui_port", 8090), c.get("webui_user", "admin"), c.get("webui_pass_hash", ""),
                                   c.get("webui_salt", ""), c.get("webui_lan_only", True))
            self.webui.snapshot = self.web_snapshot()
            self.log("Remote control on: " + ", ".join(f"http://{ip}:{self.webui.port}/" for ip in lan_addresses()))
        except OSError as e:
            self.log(f"Remote control could not start on port {c.get('webui_port')}: {e}")

    def web_snapshot(self):
        out, dl, ul = [], 0, 0
        for h in list(self.handles):
            try:
                if not h.is_valid():
                    continue
                s = h.status()
                paused = bool(s.flags & lt.torrent_flags.paused)
                state = "Stopped" if paused and not (s.flags & lt.torrent_flags.auto_managed) else \
                    ("Queued" if paused else STATES[int(s.state)] if int(s.state) < len(STATES) else "Active")
                if error_text(s):
                    state = "Error"
                out.append({"hash": ih_of(h), "name": s.name or ih_of(h), "progress": round(s.progress, 4),
                            "size": s.total_wanted, "dl": s.download_payload_rate, "ul": s.upload_payload_rate,
                            "state": state, "paused": paused})
                dl += s.download_payload_rate
                ul += s.upload_payload_rate
            except Exception:
                continue
        return {"torrents": out, "dl": dl, "ul": ul, "version": APP_VERSION}

    def run_web_actions(self):
        while True:
            try:
                action, arg = self.webui.actions.get_nowait()
            except queue.Empty:
                return
            try:
                if action == "add":
                    if arg.startswith("magnet:"):
                        self.add_magnet_link(arg, interactive=False)
                    elif arg.lower().startswith(("http://", "https://")):
                        self.add_from_url(arg, interactive=False)
                    self.log("Remote control: added a torrent")
                    continue
                h = self.handle_by_ih.get(arg)
                if h is None:
                    continue
                if action in ("start", "stop"):
                    self.set_state_selected(pause=action == "stop", hs=[h])
                else:
                    self.remove_selected(action == "remove_data", hs=[h], confirm=False)
                self.log(f"Remote control: {action} {h.status().name if h.is_valid() else arg}")
            except Exception as e:
                self.log(f"Remote control error: {e}")

    def scan_selected(self):
        """Right-click > Scan with Microsoft Defender (any time, not only after completion)."""
        if not IS_WIN or not defender_exe():
            QMessageBox.information(self, "Scan", "Microsoft Defender was not found on this PC.")
            return
        for h in self.selected_handles():
            s = h.status()
            content = os.path.join(s.save_path, s.name) if s.name else s.save_path
            if not os.path.exists(content):
                self.log(f"Scan: nothing on disk yet for {s.name}")
                continue
            w = ScanWorker(s.name, content)

            def done(name, result, w=w):
                if w in self._workers:
                    self._workers.remove(w)
                self.log(f"Defender scan of {name}: {result}")
                self.notify("Scan finished" if "THREAT" not in result else "Threat found", f"{name}: {result}")
            w.done.connect(done)
            self._workers.append(w)
            self.log(f"Scanning {s.name} with Microsoft Defender...")
            w.start()

    def process_alerts(self):
        for a in self.ses.pop_alerts():
            if isinstance(a, lt.save_resume_data_alert):
                self.write_resume(a)
            elif isinstance(a, lt.torrent_finished_alert):
                self.on_torrent_finished(a.handle)
            elif isinstance(a, lt.metadata_received_alert):
                self.apply_incomplete_ext(a.handle)
                if ih_of(a.handle) in self.first_last:
                    self.set_first_last([a.handle], True)
                request_resume(a.handle)
                self.log(f"Metadata received: {a.handle.status().name}")
            elif isinstance(a, (lt.torrent_error_alert, lt.file_error_alert)):
                self.log(f"Error: {a.message()}")
            elif isinstance(a, lt.storage_moved_alert):
                request_resume(a.handle)
                self.log(a.message())
            elif isinstance(a, lt.storage_moved_failed_alert):
                self.log(f"Move failed: {a.message()}")
            elif isinstance(a, lt.listen_failed_alert):
                self._listen_ok = False
                self.log(a.message())
            elif isinstance(a, lt.listen_succeeded_alert):
                self._listen_ok = True
            elif isinstance(a, lt.portmap_error_alert):
                self.log(a.message())

    def write_resume(self, a):
        try:
            ih = ih_of(a.handle)
        except Exception:
            return
        if ih not in self.handle_by_ih:
            return
        try:
            data = lt.write_resume_data_buf(a.params)
            path = os.path.join(STATE_DIR, f"{ih}.fastresume")
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
        except Exception as e:
            self.log(f"Could not save resume data: {e}")

    def on_torrent_finished(self, h):
        if not h.is_valid():
            return
        ih = ih_of(h)
        self.strip_incomplete_ext(h, only_complete=True)
        s = h.status()
        if ih not in self.finished_set:
            self.finished_set.add(ih)
            if s.total_payload_download > 0:
                self.log(f"Download complete: {s.name}")
                if self.config.get("notify_complete", True):
                    self.notify("Download complete", s.name)
                self.after_complete(h, s, ih)
            self.move_completed(h, s)
            if self.config.get("move_finished_torrents") and ih in self.stored_torrents:
                src = self.stored_torrents[ih]
                dst_dir = self.config.get("finished_torrents_path", "")
                if dst_dir and os.path.exists(src):
                    try:
                        os.makedirs(dst_dir, exist_ok=True)
                        dst = os.path.join(dst_dir, os.path.basename(src))
                        shutil.move(src, dst)
                        self.stored_torrents[ih] = dst
                    except Exception as e:
                        self.log(f"Could not move .torrent: {e}")
            self.save_config()
        request_resume(h)

    def after_complete(self, h, s, ih):
        """Optional Defender scan and user command for a download that just finished."""
        content = os.path.join(s.save_path, s.name) if s.name else s.save_path
        if self.config.get("defender_scan") and IS_WIN and os.path.exists(content):
            w = ScanWorker(s.name, content)

            def done(name, result, w=w):
                if w in self._workers:
                    self._workers.remove(w)
                self.log(f"Defender scan of {name}: {result}")
                if "THREAT" in result:
                    self.notify("Threat found", f"{name}: {result}")
            w.done.connect(done)
            self._workers.append(w)
            w.start()
        cmd = self.config.get("run_on_complete_cmd", "").strip()
        if self.config.get("run_on_complete") and cmd:
            full = expand_command(cmd, {"N": s.name, "F": content, "D": s.save_path,
                                        "L": self.torrent_labels.get(ih, ""), "I": ih, "Z": s.total_wanted})
            try:
                subprocess.Popen(full, shell=True, cwd=s.save_path if os.path.isdir(s.save_path) else None)
                self.log(f"Ran: {full}")
            except Exception as e:
                self.log(f"Could not run the completion command: {e}")

    def move_completed(self, h, s):
        c = self.config
        comp = c.get("completed_path", "")
        if not c.get("move_completed_enabled") or not comp:
            return
        lbl = self.torrent_labels.get(ih_of(h), "")
        target = os.path.join(comp, lbl) if (c.get("append_label_to_path") and lbl) else comp
        if c.get("only_move_from_default", True) and c.get("save_path"):
            if os.path.normcase(os.path.normpath(s.save_path)) != os.path.normcase(os.path.normpath(c["save_path"])):
                return
        if os.path.normcase(os.path.normpath(s.save_path)) == os.path.normcase(os.path.normpath(target)):
            return
        try:
            os.makedirs(target, exist_ok=True)
            h.move_storage(target)
        except Exception as e:
            self.log(f"Could not move completed download: {e}")

    def watch_folder(self):
        if not self.config.get("watch_enabled"):
            return
        d = self.config.get("watch_path", "")
        if not d or not os.path.isdir(d):
            return
        for fname in os.listdir(d):
            if not fname.lower().endswith(".torrent"):
                continue
            full = os.path.join(d, fname)
            try:
                if time.time() - os.path.getmtime(full) < 3:
                    continue                    # still being copied/downloaded: try again next round
            except OSError:
                continue
            self.log(f"Watch folder: loading {fname}")
            self.add_torrent_file(full, interactive=False)
            try:
                if self.config.get("delete_loaded_torrents"):
                    os.remove(full)
                else:
                    os.replace(full, full + ".loaded")
            except OSError:
                pass

    # -- transfer cap --
    def cap_key(self):
        p = self.config.get("transfer_cap_period", "Monthly")
        now = datetime.date.today()
        if p == "Daily":
            return now.isoformat()
        if p == "Monthly":
            return now.strftime("%Y-%m")
        return f"session-{int(self.started_at)}"

    def check_cap_period(self, startup=False):
        key = self.cap_key()
        if self.config.get("cap_period_key") != key:
            self.config["cap_period_key"] = key
            self.config["cap_used_bytes"] = 0
            if not startup:
                self.log("Transfer cap counter reset for the new period.")
            self.resume_cap_paused()

    def resume_cap_paused(self):
        for ih in self.cap_paused:
            h = self.handle_by_ih.get(ih)
            if h is not None and h.is_valid():
                h.set_flags(lt.torrent_flags.auto_managed)
                h.resume()
        self.cap_paused = []

    def enforce_cap(self):
        c = self.config
        if not c.get("transfer_cap_enabled") or self.cap_paused:
            return
        if c.get("cap_used_bytes", 0) >= float(c.get("transfer_cap_gb", 500)) * (1024 ** 3):
            for h in self.handles:
                s = h.status()
                if not (s.flags & lt.torrent_flags.paused):
                    h.unset_flags(lt.torrent_flags.auto_managed)
                    h.pause()
                    self.cap_paused.append(ih_of(h))
            if self.cap_paused:
                self.log("Transfer cap reached — all torrents paused.")
                self.notify("Transfer cap reached", "All torrents were paused. Change the cap in Preferences › Transfer Cap.")

    # -- main refresh --
    def refresh(self, tick=False):
        counts = {k: 0 for k in NAV_KEYS}
        label_counts = {}
        rows = []
        tot_dl = tot_ul = 0
        delta = 0
        any_downloading = False
        ratio_goal = float(self.config.get("seed_ratio_limit", 0.0))
        time_goal = int(self.config.get("seed_time_limit_min", 0)) * 60

        for h in list(self.handles):
            if not h.is_valid():
                continue
            s = h.status()
            ih = ih_of(h)
            lbl = self.torrent_labels.get(ih, "")
            paused = bool(s.flags & lt.torrent_flags.paused)
            user_paused = paused and not (s.flags & lt.torrent_flags.auto_managed)
            complete = s.progress >= 1.0 or s.is_seeding
            active = (s.download_rate > 0 or s.upload_rate > 0) and not paused
            err = bool(error_text(s))

            if tick:
                last = self._last_totals.get(ih, (0, 0))
                d = s.total_download - last[0] if s.total_download >= last[0] else s.total_download
                u = s.total_upload - last[1] if s.total_upload >= last[1] else s.total_upload
                self._last_totals[ih] = (s.total_download, s.total_upload)
                delta += d + u
                self.session_dl += d
                self.session_ul += u

                if complete and not paused and ih not in self.goal_done and (ratio_goal > 0 or time_goal > 0):
                    reached = (ratio_goal > 0 and share_ratio(s) >= ratio_goal) or \
                              (time_goal > 0 and seeding_seconds(s) >= time_goal)
                    if reached:
                        h.unset_flags(lt.torrent_flags.auto_managed)
                        h.pause()
                        self.goal_done.add(ih)
                        self.log(f"Seeding goal reached, stopped: {s.name}")

            if not complete and not paused:
                any_downloading = True
            counts["All"] += 1
            counts["Downloading"] += (not complete and not user_paused)
            counts["Seeding"] += (complete and not paused)
            counts["Completed"] += complete
            counts["Active"] += active
            counts["Inactive"] += not active
            counts["Stopped"] += user_paused
            counts["Errors"] += err
            if lbl:
                label_counts[lbl] = label_counts.get(lbl, 0) + 1
            tot_dl += s.download_rate
            tot_ul += s.upload_rate

            if self.search_query and self.search_query not in (s.name or "").lower():
                continue
            kind, key = self.current_filter
            if kind == "label":
                show = lbl == key
            else:
                show = {"All": True, "Downloading": not complete and not user_paused,
                        "Seeding": complete and not paused, "Completed": complete,
                        "Active": active, "Inactive": not active, "Stopped": user_paused, "Errors": err}.get(key, True)
            if show:
                rows.append((h, s, ih, lbl, paused, err))

        if tick:
            self.config["cap_used_bytes"] = self.config.get("cap_used_bytes", 0) + delta
            self.enforce_cap()
            self.check_all_done(any_downloading)
            if self._tick % 5 == 1:
                self.update_port_label()
            want_awake = any_downloading and self.config.get("prevent_standby", True)
            if want_awake != self._keep_awake:
                self._keep_awake = want_awake
                set_keep_awake(want_awake)

        # Sidebar
        self.torrents_root.setText(0, f"Torrents ({counts['All']})")
        for k, it in self.nav_items.items():
            it.setText(0, f"{k} ({counts[k]})")
        for lbl, it in self.label_items.items():
            it.setText(0, f"{lbl} ({label_counts.get(lbl, 0)})")

        # While the mouse button is held on the list (drag-selecting many torrents) leave the
        # rows alone: re-ordering them every second is what broke drag-select before 2.1.
        if tick and QApplication.mouseButtons() != Qt.MouseButton.NoButton and \
                self.table.viewport().underMouse():
            rows = None
        if rows is not None:
            self._fill_table(rows)
        h = self.get_selected_handle()
        if h:
            self.update_inspector(h)
        self._update_status(tot_dl, tot_ul, tick)

    def _fill_table(self, rows):
        # Torrent table — ordered by queue position (seeds at the end)
        rows.sort(key=lambda r: (r[1].queue_position < 0, r[1].queue_position, (r[1].name or "").lower()))
        selected = {ih_of(h) for h in self.selected_handles()}
        if self.table.rowCount() != len(rows):
            self.table.setRowCount(len(rows))
        for row, (h, s, ih, lbl, paused, err) in enumerate(rows):
            auto = bool(s.flags & lt.torrent_flags.auto_managed)
            st = int(s.state)
            if err:
                status = "Error"
            elif paused and auto:
                status = "Queued (seed)" if s.progress >= 1.0 else "Queued"
            elif paused:
                status = "Stopped" + (" (cap)" if ih in self.cap_paused else "")
            else:
                status = STATES[st] if st < len(STATES) else str(st)
                if not auto:
                    status = "[F] " + status
            qp = s.queue_position
            set_cell(self.table, row, 0, str(qp + 1) if qp >= 0 else "*")
            set_cell(self.table, row, 1, s.name or "Fetching metadata...", ih)
            set_cell(self.table, row, 2, fmt_bytes(s.total_wanted))
            set_cell(self.table, row, 3, "", float(s.progress))
            set_cell(self.table, row, 4, status)
            set_cell(self.table, row, 5, f"{s.num_seeds} ({s.list_seeds})")
            set_cell(self.table, row, 6, f"{s.num_peers - s.num_seeds} ({max(s.list_peers - s.list_seeds, 0)})")
            set_cell(self.table, row, 7, fmt_speed(s.download_rate) if s.download_rate else "")
            set_cell(self.table, row, 8, fmt_speed(s.upload_rate) if s.upload_rate else "")
            set_cell(self.table, row, 9, "" if paused else fmt_eta(s.total_wanted - s.total_wanted_done, s.download_rate))
            set_cell(self.table, row, 10, f"{share_ratio(s):.3f}")
            set_cell(self.table, row, 11, lbl)
            set_cell(self.table, row, 12, self.torrent_bandwidth.get(ih, "Normal"))

        # keep selection on the same torrents after re-ordering
        sm = self.table.selectionModel()
        cur = {self.table.item(r, 1).data(Qt.ItemDataRole.UserRole) for r in range(self.table.rowCount())
               if sm.isRowSelected(r) and self.table.item(r, 1)}
        if selected and cur != selected:
            self.table.blockSignals(True)
            self.table.clearSelection()
            for r in range(self.table.rowCount()):
                it = self.table.item(r, 1)
                if it and it.data(Qt.ItemDataRole.UserRole) in selected:
                    self.table.selectRow(r) if len(selected) == 1 else sm.select(
                        self.table.model().index(r, 0),
                        sm.SelectionFlag.Select | sm.SelectionFlag.Rows)
            self.table.blockSignals(False)

    def _update_status(self, tot_dl, tot_ul, tick):
        # Status bar, title, tray, graph
        limited = bool(self._limited)
        c = self.config
        lim = ""
        if c.get("limits_in_status", True):
            if limited:
                lim = f"   |   🐢 Limited: D {c.get('scheduler_dl_kbps')} / U {c.get('scheduler_ul_kbps')} kB/s"
            else:
                d, u = c.get("max_dl_kbps", 0), c.get("max_ul_kbps", 0)
                lim = f"   |   Limits: D {d or '∞'} / U {u or '∞'} kB/s"
        cap = ""
        if c.get("transfer_cap_enabled"):
            cap = f"   |   Cap: {fmt_bytes(c.get('cap_used_bytes', 0))} / {c.get('transfer_cap_gb')} GB"
        try:
            dht = self.ses.status().dht_nodes
        except Exception:
            dht = 0
        self.status_label.setText(
            f"DHT: {dht} nodes   |   D: {fmt_speed(tot_dl)}  T: {fmt_bytes(self.session_dl)}   |   "
            f"U: {fmt_speed(tot_ul)}  T: {fmt_bytes(self.session_ul)}{lim}{cap}")
        if c.get("speed_in_title"):
            self.setWindowTitle(f"[D: {fmt_speed(tot_dl)} U: {fmt_speed(tot_ul)}] {self.base_title}")
        elif self.windowTitle() != self.base_title:
            self.setWindowTitle(self.base_title)
        self.tray_icon.setToolTip(f"{APP_NAME}\nD: {fmt_speed(tot_dl)}\nU: {fmt_speed(tot_ul)}")
        if tick:
            self.speed_graph.add(tot_dl, tot_ul, f"Session: ↓ {fmt_bytes(self.session_dl)}  ↑ {fmt_bytes(self.session_ul)}")

    # ------------------------------------------------------------------ dialogs
    def open_preferences(self):
        PreferencesDialog(self.config, self).exec()

    def open_create_torrent(self):
        CreateTorrentDialog(self).exec()

    def show_about(self):
        msg = QMessageBox(self)
        msg.setWindowTitle(f"About {APP_NAME}")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText(
            f"<h2>{APP_NAME} {APP_VERSION} — Free Edition</h2>"
            f"<p><b>Developer:</b> {ORG}</p>"
            "<p><b>Website:</b> <a href='https://smartupworld.com'>https://smartupworld.com</a></p>"
            "<p><b>License:</b> free and open source (GPL-3.0), no ads, no tracking - "
            "<a href='https://github.com/smartupworldwebsolutions/storrent'>source code on GitHub</a></p>"
            + (f"<p>Portable mode - data in {DATA_DIR}</p>" if is_portable() else "") +
            f"<p>libtorrent {lt.__version__}</p>"
            "<br><p>Full-featured BitTorrent client: stream while downloading with the built-in player, "
            "file converter, Microsoft Defender scan, VPN kill switch, phone remote control, bandwidth "
            "priority, default and completed folders, watch folders, proxy &amp; VPN binding, IP blocklists, "
            "scheduler, transfer cap, labels, RSS auto-downloader and torrent creator.</p>"
            "<p style='font-size:small'>Peer countries: <a href='https://db-ip.com'>IP Geolocation by DB-IP</a> "
            "(CC BY 4.0). Player and converter use FFmpeg.</p>")
        msg.exec()

    # ------------------------------------------------------------------ window events
    def changeEvent(self, event):
        if event.type() == event.Type.WindowStateChange and self.isMinimized():
            if self.config.get("minimize_btn_to_tray", False):
                QTimer.singleShot(0, self.hide_to_tray)
        super().changeEvent(event)

    def closeEvent(self, event):
        if self._shutting_down:
            event.accept()
            return
        if self.config.get("close_btn_to_tray", True):
            event.ignore()
            self.hide_to_tray()
            if not getattr(self, "_tray_hint_shown", False):
                self._tray_hint_shown = True
                self.notify(APP_NAME, "Still running in the system tray. Right-click the tray icon to exit.")
        else:
            event.ignore()
            self.quit_application()

    def quit_application(self):
        if self.config.get("confirm_critical_seeder", True):
            critical = [h.status().name for h in self.handles
                        if h.is_valid() and h.status().is_seeding and h.status().num_peers > 0
                        and 0 <= h.status().distributed_copies < 1.0]
            if critical:
                if QMessageBox.question(self, "Critical seeder",
                                        "You are the only full source for:\n" + "\n".join(critical[:5]) +
                                        "\n\nExit anyway?") != QMessageBox.StandardButton.Yes:
                    return
        if self.config.get("confirm_exit", True):
            if QMessageBox.question(self, f"Exit {APP_NAME}", f"Are you sure you want to exit {APP_NAME}?") \
                    != QMessageBox.StandardButton.Yes:
                return
        self.shutdown()
        QApplication.instance().quit()

    def shutdown(self):
        if self._shutting_down:
            return
        self._shutting_down = True
        self.timer.stop()
        if getattr(self, "webui", None) is not None:
            self.webui.stop()
            self.webui = None
        for pw in getattr(self, "players", []):
            try:
                pw.close()
            except Exception:
                pass
        try:
            self.ses.pause()
        except Exception:
            pass
        outstanding = sum(1 for h in self.handles if h.is_valid() and request_resume(h))
        deadline = time.time() + 8
        while outstanding > 0 and time.time() < deadline:
            if not self.ses.wait_for_alert(500):
                continue
            for a in self.ses.pop_alerts():
                if isinstance(a, lt.save_resume_data_alert):
                    self.write_resume(a)
                    outstanding -= 1
                elif isinstance(a, lt.save_resume_data_failed_alert):
                    outstanding -= 1
        try:
            with open(SESSION_FILE, "wb") as f:
                f.write(lt.write_session_params_buf(self.ses.session_state()))
        except Exception:
            pass
        self.save_config()
        set_keep_awake(False)
        self.tray_icon.hide()
        try:
            self.ipc.close()
        except Exception:
            pass


# ----------------------------------------------------------------------------
# Single instance + startup
# ----------------------------------------------------------------------------
def send_to_running_instance(args, wait_ms=700):
    sock = QLocalSocket()
    sock.connectToServer(IPC_NAME)
    if not sock.waitForConnected(wait_ms):
        return False
    sock.write(json.dumps([os.path.abspath(a) if os.path.isfile(a) else a for a in args]).encode("utf-8"))
    sock.flush()
    sock.waitForBytesWritten(1500)
    sock.disconnectFromServer()
    return True


def _log_uncaught(exc_type, exc, tb):
    # PyQt6 aborts the whole app on an unhandled error inside a slot; log it instead.
    try:
        import traceback
        with open(os.path.join(tempfile.gettempdir(), "storrent-error.log"), "a", encoding="utf-8") as f:
            f.write("".join(traceback.format_exception(exc_type, exc, tb)) + "\n")
    except Exception:
        pass


def self_test():
    """`STorrent.exe --selftest`: checks the parts PyInstaller can miss (used by the build). Exit 0 = ok."""
    app = QApplication.instance() or QApplication(sys.argv)
    problems = []
    if not HAS_PLAYER:
        problems.append("Qt Multimedia missing")
    else:
        try:
            if not QMediaPlayer().isAvailable():
                problems.append("media player backend (FFmpeg plugin) missing")
        except Exception as e:
            problems.append(f"media player: {e}")
    for mod in SELFTEST_MODULES:
        try:
            __import__(mod)
        except Exception as e:
            problems.append(f"{mod}: {e}")
    out = os.path.join(tempfile.gettempdir(), "storrent-selftest.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(problems) or "ok")
    del app
    return 1 if problems else 0


SELFTEST_MODULES = ["av"]


def main():
    sys.excepthook = _log_uncaught
    args = sys.argv[1:]
    if "--selftest" in args:
        return self_test()
    if IS_WIN:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{ORG}.STorrentPro")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)

    # 1) Already running? Hand our arguments over and quit.
    if send_to_running_instance(args):
        return 0
    if IS_WIN:
        kernel32 = ctypes.windll.kernel32
        main._mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
        if kernel32.GetLastError() == 183:          # another copy is starting right now
            for _ in range(20):
                if send_to_running_instance(args, 300):
                    return 0
                time.sleep(0.2)
            return 0

    # 2) We are the first instance: start listening for later launches.
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(IPC_NAME):
        QLocalServer.removeServer(IPC_NAME)
        server.listen(IPC_NAME)

    os.makedirs(DATA_DIR, exist_ok=True)
    window = STorrentClient(server, args)
    # Store version: Windows' startup task cannot pass --minimized, so a launch in the first
    # minutes after sign-in is treated as "started with Windows".
    boot_start = IS_PACKAGED and not args and system_uptime_seconds() < 240 and \
        window.config.get("start_minimized", True)
    if ("--minimized" in args or boot_start) and QSystemTrayIcon.isSystemTrayAvailable():
        window.hide_to_tray()
    else:
        window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
