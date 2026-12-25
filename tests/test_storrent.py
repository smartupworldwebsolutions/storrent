"""Automatic tests for STorrent Pro. Run:  python -m pytest -q tests
They run without a screen (Qt "offscreen") and use a temporary data folder."""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["STORRENT_DATA_DIR"] = tempfile.mkdtemp(prefix="storrent-test-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
import storrent as st  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from PyQt6.QtNetwork import QLocalServer  # noqa: E402

MAGNET = "magnet:?xt=urn:btih:" + "ab" * 20 + "&dn=test-file&tr=udp%3A%2F%2Ftracker.example.org%3A1337"
MAGNET2 = "magnet:?xt=urn:btih:" + "cd" * 20 + "&dn=second"


# ---------------------------------------------------------------- helpers
def test_fmt_bytes_and_eta():
    assert st.fmt_bytes(0) == "0.0 B"
    assert st.fmt_bytes(1536) == "1.5 kB"
    assert st.fmt_eta(0, 10) == ""
    assert st.fmt_eta(100, 0) == "∞"
    assert st.fmt_eta(90, 1) == "1m 30s"


def test_version_compare():
    assert st._ver_tuple("2.1.0") > st._ver_tuple("2.0.4")
    assert st._ver_tuple("v2.0.10") > st._ver_tuple("2.0.9")


def test_time_window():
    assert st.in_time_window(9, 18, 9) and not st.in_time_window(9, 18, 18)
    assert st.in_time_window(22, 6, 23) and st.in_time_window(22, 6, 3) and not st.in_time_window(22, 6, 12)
    assert st.in_time_window(5, 5, 14)          # same start and end = all day


def test_expand_command():
    out = st.expand_command('unpack "%F" to "%D" (%N, %L, %Z)',
                            {"F": r"C:\dl\x", "D": r"C:\dl", "N": "x", "L": "Linux", "Z": 5})
    assert out == r'unpack "C:\dl\x" to "C:\dl" (x, Linux, 5)'


def test_fmt_peer_ipv6():
    assert st.fmt_peer(("1.2.3.4", 80)) == "1.2.3.4:80"
    assert st.fmt_peer(("2001:db8::1", 80)) == "[2001:db8::1]:80"


def test_recent_folders():
    lst = st.push_recent([], "C:/a")
    lst = st.push_recent(lst, "C:/b")
    lst = st.push_recent(lst, "C:/a")
    assert lst == ["C:/a", "C:/b"]
    assert len(st.push_recent([str(i) for i in range(20)], "new", keep=10)) == 10


def test_parse_feed_rss_and_atom():
    rss = b"""<rss><channel><item><title>Ubuntu 24.04</title>
              <enclosure url="https://example.org/u.torrent"/></item></channel></rss>"""
    atom = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Debian</title>
               <link href="magnet:?xt=urn:btih:abc"/></entry></feed>"""
    assert st.parse_feed(rss, "f")[0] == {"title": "Ubuntu 24.04", "feed": "f", "link": "https://example.org/u.torrent"}
    assert st.parse_feed(atom, "f")[0]["link"].startswith("magnet:")


def test_defaults_have_new_settings():
    for k in ("check_updates", "watch_clipboard", "run_on_complete", "defender_scan", "when_done_action",
              "recent_folders", "table_header_state"):
        assert k in st.DEFAULTS


# ---------------------------------------------------------------- window
@pytest.fixture(scope="module")
def win():
    app = QApplication.instance() or QApplication([])
    server = QLocalServer()
    server.listen(f"storrent-test-{os.getpid()}")
    w = st.STorrentClient(server, [])
    w.config["confirm_delete_torrent"] = False
    w.config["save_path"] = tempfile.mkdtemp(prefix="storrent-dl-")
    w.config["use_default_save_path"] = True
    yield w
    w.shutdown()
    app.processEvents()


def test_add_magnet_and_duplicate(win):
    h = win.add_magnet_link(MAGNET, interactive=False)
    assert h is not None and len(win.handles) == 1
    again = win.add_magnet_link(MAGNET, interactive=False)    # same torrent: no second copy
    assert len(win.handles) == 1 and (again is None or st.ih_of(again) == st.ih_of(h))
    win.add_magnet_link(MAGNET2, interactive=False)
    win.refresh(tick=True)
    assert win.table.rowCount() == 2


def test_select_all_and_priority(win):
    win.refresh(tick=True)
    win.table.setFocus()
    win.select_all()
    assert len(win.selected_handles()) == 2
    win.move_queue("bottom")
    win.move_queue("top")
    win.refresh(tick=True)
    assert len(win.selected_handles()) == 2          # selection survives the refresh


def test_first_last_and_super_seed_flags(win):
    hs = win.selected_handles()
    win.set_first_last(hs, True)                     # no metadata yet: remembered for later
    assert all(st.ih_of(h) in win.first_last for h in hs)
    win.set_first_last(hs, False)
    assert not win.first_last
    win.set_super_seeding(hs, True)
    win.set_super_seeding(hs, False)


def test_when_done_menu(win):
    win.set_when_done("Sleep")
    assert win.when_done_actions["Sleep"].isChecked()
    win.set_when_done("Nothing")
    win._was_downloading = True
    win.check_all_done(False)                         # action "Nothing": no countdown
    assert win._done_dialog is None


def test_header_state_saved(win):
    win.table.horizontalHeader().setSectionHidden(10, True)
    win.save_config()
    assert win.config["table_header_state"]
    win.reset_header()
    assert not win.table.horizontalHeader().isSectionHidden(10)


def test_port_label(win):
    win.update_port_label()
    assert "Port" in win.port_label.text()


def test_remove(win):
    win.table.setFocus()
    win.select_all()
    win.remove_selected(False)
    assert win.handles == [] and win.table.rowCount() == 0
