"""Automatic tests for STorrent Pro. Run:  python -m pytest -q tests
They run without a screen (Qt "offscreen") and use a temporary data folder."""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["STORRENT_DATA_DIR"] = tempfile.mkdtemp(prefix="storrent-test-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time  # noqa: E402
import json  # noqa: E402
import urllib.request  # noqa: E402
import pytest  # noqa: E402
import libtorrent as lt  # noqa: E402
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


# ---------------------------------------------------------------- 2.2 streaming
def test_stream_buffer_target():
    assert st.stream_buffer_target(1000) == 1000                        # small file: all of it
    assert st.stream_buffer_target(100 * 1024 ** 2) == st.STREAM_MIN_BUFFER
    assert st.stream_buffer_target(500 * 1024 ** 2) == int(500 * 1024 ** 2 * 0.02)
    assert st.stream_buffer_target(10 * 1024 ** 3) == st.STREAM_MAX_BUFFER


def test_stream_piece_plan_and_status():
    # file starts inside piece 2 (piece = 100 bytes), 1000 bytes long -> pieces 2..12
    head, tail = st.stream_piece_plan(250, 1000, 100, 300)
    assert head == [2, 3, 4, 5] and tail == [11, 12]
    have = {2, 3, 12}
    frac, ready = st.stream_buffer_status(lambda p: p in have, head, tail)
    assert not ready and abs(frac - 3 / 6) < 1e-9
    have = {2, 4, 5, 11, 12}                        # gap at 3: head not contiguous
    assert st.stream_buffer_status(lambda p: p in have, head, tail)[0] == 3 / 6
    have = set(range(2, 13))
    assert st.stream_buffer_status(lambda p: p in have, head, tail) == (1.0, True)
    # tiny file in one piece: no separate tail
    assert st.stream_piece_plan(0, 50, 100, 50) == ([0], [])


def make_local_torrent(size=3 * 1024 * 1024, name="clip.mp4"):
    """A real torrent whose data already exists on disk. Returns (torrent_path, data_dir)."""
    data_dir = tempfile.mkdtemp(prefix="storrent-data-")
    with open(os.path.join(data_dir, name), "wb") as f:
        f.write(os.urandom(size))
    fs = lt.file_storage()
    lt.add_files(fs, os.path.join(data_dir, name))
    ct = lt.create_torrent(fs, 256 * 1024)
    lt.set_piece_hashes(ct, data_dir)
    tpath = os.path.join(tempfile.mkdtemp(prefix="storrent-t-"), name + ".torrent")
    with open(tpath, "wb") as f:
        f.write(lt.bencode(ct.generate()))
    return tpath, data_dir


def wait_for(cond, seconds=15):
    app = QApplication.instance()
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.1)
    return False


def test_stream_dialog_plays_when_buffered(win, monkeypatch):
    played = []
    monkeypatch.setattr(win, "open_media_path", lambda p: played.append(p))
    tpath, data_dir = make_local_torrent()
    h = win.add_torrent_file(tpath, interactive=False, save_dir=data_dir)
    assert h is not None
    assert wait_for(lambda: h.status().state == lt.torrent_status.seeding or h.status().progress >= 1.0)
    dlg = st.StreamDialog(win, h, 0)
    assert wait_for(lambda: played, 10)
    assert played[0].endswith("clip.mp4") and not dlg.isVisible()


# ---------------------------------------------------------------- 2.2 built-in player
def make_wav(seconds=2):
    import wave
    path = os.path.join(tempfile.mkdtemp(prefix="storrent-wav-"), "tone.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x10" * 8000 * seconds)
    return path


def test_fmt_clock():
    assert st.fmt_clock(0) == "0:00" and st.fmt_clock(65_000) == "1:05" and st.fmt_clock(3_725_000) == "1:02:05"


@pytest.mark.skipif(not st.HAS_PLAYER, reason="Qt Multimedia not installed")
def test_player_window_loads_media(win):
    path = make_wav()
    win.config["builtin_player"] = True
    win.open_media_path(path)
    pw = win.players[-1]
    assert wait_for(lambda: pw.player.duration() > 0, 10), pw.player.errorString()
    pw.toggle_play()
    pw.close()


def test_player_off_uses_default_player(win, monkeypatch):
    opened = []
    monkeypatch.setattr(win, "open_external", lambda p: opened.append(p))
    win.config["builtin_player"] = False
    win.open_media_path("x.mp4")
    assert opened == ["x.mp4"]
    win.config["builtin_player"] = True


# ---------------------------------------------------------------- 2.2 converter
def make_test_video(seconds=1, w=160, h=120, vcodec="mpeg4", ext=".avi"):
    import av
    from fractions import Fraction
    path = os.path.join(tempfile.mkdtemp(prefix="storrent-vid-"), "sample" + ext)
    out = av.open(path, "w")
    vs = out.add_stream(vcodec, rate=10)
    vs.width, vs.height, vs.pix_fmt = w, h, "yuv420p"
    aus = out.add_stream("aac" if ext == ".mp4" else "mp2", rate=44100)
    aus.layout = "mono"
    for i in range(seconds * 10):
        f = av.VideoFrame(w, h, "yuv420p")
        for plane in f.planes:
            plane.update(bytes([i * 20 % 256]) * plane.buffer_size)
        f.pts = i
        f.time_base = Fraction(1, 10)
        for p in vs.encode(f):
            out.mux(p)
    n = 0
    while n < 44100 * seconds:
        af = av.AudioFrame(format="s16", layout="mono", samples=1024)
        af.planes[0].update(b"\x00\x01" * 1024)
        af.sample_rate, af.pts, af.time_base = 44100, n, Fraction(1, 44100)
        for p in aus.encode(af):
            out.mux(p)
        n += 1024
    for s in (vs, aus):
        for p in s.encode(None):
            out.mux(p)
    out.close()
    return path


def test_scaled_size_and_names():
    assert st.scaled_size(1920, 1080, 720) == (1280, 720)
    assert st.scaled_size(640, 360, 720) == (640, 360)          # never upscale
    assert st.scaled_size(1001, 563, 720) == (1000, 562)        # even numbers
    assert st.convert_output_name(r"C:\dl\Movie.mkv.!st".replace("\\", os.sep), "Phone - MP4 720p").endswith(
        "Movie (Phone).mp4")
    assert st.convert_output_name("a/b.mkv", "Audio only - MP3").endswith("b (Audioonly).mp3")


@pytest.mark.parametrize("preset", ["Phone - MP4 720p", "Tablet / TV - MP4 1080p", "Audio only - MP3"])
def test_convert_presets(preset):
    import av
    src = make_test_video()
    dst = st.convert_output_name(src, preset)
    seen = []
    st.convert_media(src, dst, preset, seen.append)
    assert seen and seen[-1] == 1.0
    with av.open(dst) as c:
        assert c.duration and c.duration / av.time_base > 0.5
        if preset.startswith("Audio"):
            assert not c.streams.video and c.streams.audio[0].codec_context.name.startswith("mp3")
        else:
            assert c.streams.video[0].codec_context.name == "h264"
            assert c.streams.audio[0].codec_context.name == "aac"


def test_convert_quick_remux_and_refuse():
    import av
    src = make_test_video(vcodec="libx264", ext=".mp4")
    dst = src.replace(".mp4", " (Quick).mp4")
    st.convert_media(src, dst, "Quick MP4 (no re-encode, fast)")
    with av.open(dst) as c:
        assert c.streams.video[0].codec_context.name == "h264"
    bad = make_test_video(vcodec="mpeg4", ext=".avi")              # mp2 audio cannot be copied into mp4
    with pytest.raises(ValueError):
        st.convert_media(bad, bad + ".mp4", "Quick MP4 (no re-encode, fast)")
    assert not os.path.exists(bad + ".mp4")                         # half-written file removed


def test_convert_cancel_removes_file():
    src = make_test_video(seconds=2)
    dst = src + ".out.mp4"
    with pytest.raises(st.ConvertCancelled):
        st.convert_media(src, dst, "Phone - MP4 720p", cancelled=lambda: True)
    assert not os.path.exists(dst)


def test_convert_dialog_runs(win):
    src = make_test_video()
    dlg = st.ConvertDialog(win, src)
    dlg.cmb.setCurrentText("Audio only - MP3")
    dlg.start()
    assert wait_for(lambda: dlg.worker is None, 30)
    assert dlg.msg.text().startswith("Done"), dlg.msg.text()
    dlg.close()


# ---------------------------------------------------------------- 2.2 scan + VPN kill switch
def test_interface_present():
    ifaces = {"Ethernet": ["192.168.1.5"], "ProtonVPN": ["10.8.0.2", "fe80::1"]}
    assert st.interface_present("protonvpn", ifaces) is True        # by name, any case
    assert st.interface_present("10.8.0.2", ifaces) is True         # by IP
    assert st.interface_present("10.9.9.9", ifaces) is False
    assert st.interface_present("", ifaces) is None                 # not bound: nothing to watch
    assert st.interface_present("10.8.0.2", None) is None           # cannot read: never pause
    assert isinstance(st.local_interfaces(), dict)


def test_vpn_kill_switch(win):
    win.config["bind_interface"] = "10.8.0.2"
    win.config["vpn_kill_switch"] = True
    win.check_vpn({"Ethernet": ["192.168.1.5"]})
    assert win.vpn_down and win.ses.is_paused() and not win.vpn_label.isHidden()
    win.check_vpn({"VPN": ["10.8.0.2"]})
    assert not win.vpn_down and not win.ses.is_paused() and win.vpn_label.isHidden()
    win.config["vpn_kill_switch"] = False                         # switch off: never pauses
    win.check_vpn({"Ethernet": ["192.168.1.5"]})
    assert not win.vpn_down
    win.config["bind_interface"] = ""
    win.apply_session_settings()


def test_scan_menu_without_defender(win, monkeypatch):
    shown = []
    monkeypatch.setattr(st.QMessageBox, "information", lambda *a: shown.append(a))
    monkeypatch.setattr(st, "defender_exe", lambda: "")
    win.scan_selected()
    assert shown                                                  # tells the user instead of failing


# ---------------------------------------------------------------- 2.2 remote control
def test_password_and_basic_auth():
    import base64
    salt = "00" * 16
    hsh = st.hash_password("secret1", salt)
    good = "Basic " + base64.b64encode(b"admin:secret1").decode()
    bad = "Basic " + base64.b64encode(b"admin:wrong").decode()
    assert st.check_basic_auth(good, "admin", hsh, salt)
    assert not st.check_basic_auth(bad, "admin", hsh, salt)
    assert not st.check_basic_auth(good, "other", hsh, salt)
    assert not st.check_basic_auth(good, "admin", "", "")          # no password set: nobody gets in
    assert not st.check_basic_auth("Basic !!!", "admin", hsh, salt)


def test_client_allowed():
    assert st.client_allowed("127.0.0.1") and st.client_allowed("192.168.1.20") and st.client_allowed("10.0.0.5")
    assert st.client_allowed("::ffff:192.168.1.20") and st.client_allowed("fe80::1%12")
    assert not st.client_allowed("8.8.8.8") and st.client_allowed("8.8.8.8", lan_only=False)
    assert not st.client_allowed("not-an-ip")


def _http(url, method="GET", body=None, user="admin", pw="secret1", ctype="application/json"):
    import base64
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None)
    if user:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{user}:{pw}".encode()).decode())
    if body is not None:
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.request.HTTPError as e:
        return e.code, e.read()


def test_webui_end_to_end(win):
    salt = "11" * 16
    win.config.update({"webui_enabled": True, "webui_port": 0, "webui_user": "admin",
                       "webui_salt": salt, "webui_pass_hash": st.hash_password("secret1", salt)})
    win.update_webui()
    assert win.webui is not None
    base = f"http://127.0.0.1:{win.webui.port}"
    assert _http(base + "/", user=None)[0] == 401                  # login needed
    assert _http(base + "/", pw="nope")[0] == 401
    code, page = _http(base + "/")
    assert code == 200 and b"STorrent Pro" in page
    assert _http(base + "/api/add", "POST", {"url": MAGNET}, ctype="text/plain")[0] == 415   # forms from other sites
    assert _http(base + "/api/add", "POST", {"url": MAGNET})[0] == 202
    before = len(win.handles)
    win.on_tick()                                                   # the window runs the command
    assert len(win.handles) == before + 1
    code, data = _http(base + "/api/torrents")
    items = json.loads(data)["torrents"]
    ih = "ab" * 20
    assert code == 200 and any(t["hash"] == ih for t in items)
    assert _http(base + "/api/action", "POST", {"hash": ih, "action": "stop"})[0] == 202
    win.on_tick()
    assert win.handle_by_ih[ih].status().flags & lt.torrent_flags.paused
    assert _http(base + "/api/action", "POST", {"hash": "zz", "action": "remove"})[0] == 400
    assert _http(base + "/api/action", "POST", {"hash": ih, "action": "remove"})[0] == 202
    win.on_tick()
    assert ih not in win.handle_by_ih
    win.config["webui_enabled"] = False
    win.update_webui()
    assert win.webui is None


def test_preferences_remote_password(win, monkeypatch):
    monkeypatch.setattr(st.QMessageBox, "warning", lambda *a: None)
    d = st.PreferencesDialog(win.config, win)
    d.webui_new_pass.setText("abc")                                # too short: not saved
    d.collect_values()
    assert d.config.get("webui_pass_hash", "") == win.config.get("webui_pass_hash", "")
    d.webui_new_pass.setText("longenough")
    d.collect_values()
    assert d.config["webui_pass_hash"] == st.hash_password("longenough", d.config["webui_salt"])
    assert "longenough" not in json.dumps(d.config)                # never stored as plain text
    d.reject()


# ---------------------------------------------------------------- 2.2 bandwidth priority
def test_split_limit_weights():
    out = st.split_limit(600_000, {"hi": (3, 10**9), "mid": (2, 10**9), "lo": (1, 10**9)})
    assert out == {"hi": 300_000, "mid": 200_000, "lo": 100_000}
    assert st.split_limit(0, {"a": (3, 0)}) == {} and st.split_limit(1000, {}) == {}


def test_split_limit_gives_unused_share_away():
    # "hi" only manages 10 kB/s: it keeps 15 kB/s, the rest goes to the others by weight
    out = st.split_limit(600_000, {"hi": (3, 10_000), "mid": (2, 10**9), "lo": (1, 10**9)})
    assert out["hi"] == 15_000
    assert out["mid"] == int(585_000 * 2 / 3) and out["lo"] == int(585_000 / 3)
    assert sum(out.values()) <= 600_000 + 2


def test_bandwidth_priority_applies_only_with_limit(win):
    win.add_magnet_link(MAGNET, interactive=False)
    win.add_magnet_link(MAGNET2, interactive=False)
    h1, h2 = win.handle_by_ih["ab" * 20], win.handle_by_ih["cd" * 20]
    win.set_bandwidth_priority([h1], "High")
    assert win.bw_managed == set()                                  # no global limit: nothing changes
    started = lambda: all(not (h.status().flags & lt.torrent_flags.paused) for h in (h1, h2))  # noqa: E731
    assert wait_for(started, 10)                                    # queued -> started by libtorrent
    win.config["max_dl_kbps"] = 500
    win.allocate_bandwidth()
    assert win.bw_managed == {"ab" * 20, "cd" * 20}
    assert h1.download_limit() > 0 and h2.download_limit() > 0
    win.config["max_dl_kbps"] = 0
    win.allocate_bandwidth()
    assert win.bw_managed == set() and h1.download_limit() <= 0     # limits handed back
    win.refresh(tick=True)
    col = [win.table.item(r, 12).text() for r in range(win.table.rowCount())]
    assert "High" in col and "Normal" in col
    win.table.setFocus()
    win.select_all()
    win.remove_selected(False)
    assert not win.torrent_bandwidth


# ---------------------------------------------------------------- 2.2 peer country
def _builder():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "build_country_db.py")
    spec = importlib.util.spec_from_file_location("build_country_db", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_country_db_build_and_lookup():
    rows = [("0.0.0.0", "0.255.255.255", "ZZ"), ("1.0.0.0", "1.0.0.255", "AU"), ("1.0.1.0", "1.0.3.255", "CN"),
            ("1.0.4.0", "1.0.7.255", "CN"), ("8.8.8.0", "8.8.8.255", "US"),
            ("2001:4860::", "2001:4860:ffff:ffff:ffff:ffff:ffff:ffff", "US"), ("2a00:1450::", "2a00:1450:ffff::", "IE")]
    db = st.CountryDB(_builder().build(rows))
    assert db.lookup("1.0.0.9") == "AU" and db.lookup("1.0.5.1") == "CN" and db.lookup("8.8.8.8") == "US"
    assert db.lookup("0.1.2.3") == "" and db.lookup("1.0.8.1") == "" and db.lookup("9.9.9.9") == ""  # ZZ + gaps
    assert db.lookup("::ffff:8.8.8.8") == "US" and db.lookup("2001:4860:4860::8888") == "US"
    assert db.lookup("2a00:1450:4001::1") == "IE" and db.lookup("nonsense") == ""
    assert len(db.v4) == 6                          # the two CN ranges were merged


def test_country_of_real_file_if_present():
    if not os.path.exists(st.resource_path("countries.bin")):
        pytest.skip("countries.bin is built by the GitHub build")
    assert st.country_of("8.8.8.8") == "US" and st.country_of("192.168.1.1") == ""


# ---------------------------------------------------------------- 2.2.1 start with Windows
class FakeWinreg:
    """Pretend registry. blocked=True: writes are silently dropped (what happened on pain)."""
    HKEY_CURRENT_USER, KEY_SET_VALUE, REG_SZ = 1, 2, 1

    def __init__(self, blocked=False):
        self.store, self.blocked = {}, blocked

    class _Key:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def OpenKey(self, *a):
        return self._Key()

    def QueryValueEx(self, k, name):
        if name not in self.store:
            raise FileNotFoundError(name)
        return self.store[name], 1

    def SetValueEx(self, k, name, _r, _t, value):
        if not self.blocked:
            self.store[name] = value

    def DeleteValue(self, k, name):
        if name not in self.store:
            raise FileNotFoundError(name)
        del self.store[name]


@pytest.mark.parametrize("blocked", [False, True])
def test_set_autostart_checks_and_falls_back(monkeypatch, tmp_path, blocked):
    fake = FakeWinreg(blocked)
    monkeypatch.setitem(sys.modules, "winreg", fake)
    monkeypatch.setattr(st, "IS_WIN", True)
    monkeypatch.setattr(st, "IS_PACKAGED", False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    sfile = st.startup_folder_file()
    assert st.set_autostart(True) is True and st.is_autostart()
    if blocked:
        assert os.path.exists(sfile) and "--minimized" in open(sfile).read()
    else:
        assert "--minimized" in fake.store[st.APP_NAME] and not os.path.exists(sfile)
    assert st.set_autostart(False) is True and not st.is_autostart() and not os.path.exists(sfile)
