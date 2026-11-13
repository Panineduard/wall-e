"""Wi-Fi: saved networks, connecting, and a setup access point.

Networks live in /wifi.json on the board (a list, newest first), so they can
be added from the web page without re-uploading code. config.WIFI_SSID stays
as a built-in fallback.

If no known network is in reach at boot, Wall-E opens his own network
(config.SETUP_AP_SSID). Join it with a phone: a tiny DNS responder answers
every lookup with the robot's address, so the phone pops up the setup page
by itself (captive portal), where you pick a network and type its password.
"""
import network
import socket
import ujson
import utime
import _thread
import config

_FILE = "/wifi.json"
_sta = network.WLAN(network.STA_IF)
_ap = network.WLAN(network.AP_IF)
_setup = [False]              # True while the setup access point is up
_last_error = [""]


# ── saved networks ───────────────────────────────────────────────────────────
def saved():
    """[{"ssid":..., "password":...}, ...], newest first."""
    try:
        with open(_FILE) as f:
            nets = ujson.load(f)
        return [n for n in nets if isinstance(n, dict) and n.get("ssid")]
    except (OSError, ValueError):
        return []


def _write(nets):
    with open(_FILE, "w") as f:
        ujson.dump(nets, f)


def remember(ssid, password):
    nets = [n for n in saved() if n["ssid"] != ssid]
    nets.insert(0, {"ssid": ssid, "password": password})
    _write(nets[:8])


def forget(ssid):
    _write([n for n in saved() if n["ssid"] != ssid])


def _candidates():
    nets = saved()
    if config.WIFI_SSID and all(n["ssid"] != config.WIFI_SSID for n in nets):
        nets.append({"ssid": config.WIFI_SSID, "password": config.WIFI_PASSWORD})
    return nets


# ── scanning / connecting ────────────────────────────────────────────────────
def scan():
    """Nearby networks, strongest first: [{"ssid", "rssi", "secure"}]."""
    _sta.active(True)
    seen = {}
    try:
        for r in _sta.scan():
            ssid = r[0].decode("utf-8", "ignore")
            if ssid and (ssid not in seen or r[3] > seen[ssid]["rssi"]):
                seen[ssid] = {"ssid": ssid, "rssi": r[3], "secure": r[4] != 0}
    except OSError as e:
        print("[WIFI] scan failed:", e)
    return sorted(seen.values(), key=lambda n: -n["rssi"])


def _try(ssid, password, timeout_s):
    print("[WIFI] trying", ssid)
    try:
        _sta.disconnect()
    except OSError:
        pass
    _sta.connect(ssid, password)
    for _ in range(timeout_s * 4):
        if _sta.isconnected():
            print("[WIFI] connected to", ssid, ip())
            return True
        st = _sta.status()
        if st in (network.STAT_WRONG_PASSWORD, network.STAT_NO_AP_FOUND,
                  network.STAT_CONNECT_FAIL):
            break
        utime.sleep_ms(250)
    _last_error[0] = {network.STAT_WRONG_PASSWORD: "wrong password",
                      network.STAT_NO_AP_FOUND: "network not found"}.get(
                          _sta.status(), "could not connect")
    print("[WIFI]", ssid, "-", _last_error[0])
    return False


def connect():
    """Try every known network that is in range, strongest first.

    Returns True when connected. Never raises — the caller falls back to the
    setup access point instead of crashing at boot.
    """
    _sta.active(True)
    if _sta.isconnected():
        return True
    known = {n["ssid"]: n["password"] for n in _candidates()}
    if not known:
        return False
    visible = [n["ssid"] for n in scan()]
    order = [s for s in visible if s in known] or list(known)   # hidden SSIDs
    for ssid in order:
        if _try(ssid, known[ssid], config.WIFI_TIMEOUT_S):
            return True
    return False


def join(ssid, password):
    """Connect to a network chosen on the web page; save it on success."""
    _sta.active(True)
    if _try(ssid, password, config.WIFI_TIMEOUT_S):
        remember(ssid, password)
        return True
    return False


def ensure():
    if not _sta.isconnected():
        connect()


def connected():
    return _sta.isconnected()


def ssid():
    try:
        return _sta.config("essid") if _sta.isconnected() else ""
    except (OSError, ValueError):
        return ""


def ip():
    if _sta.isconnected():
        return _sta.ifconfig()[0]
    if _setup[0]:
        return _ap.ifconfig()[0]
    return "0.0.0.0"


def last_error():
    return _last_error[0]


def in_setup():
    return _setup[0]


# ── setup access point + captive portal ──────────────────────────────────────
def start_setup():
    """Open the robot's own network so a phone can configure Wi-Fi."""
    _ap.active(True)
    pw = config.SETUP_AP_PASSWORD
    if pw and len(pw) >= 8:
        _ap.config(essid=config.SETUP_AP_SSID, password=pw,
                   authmode=network.AUTH_WPA2_PSK)
    else:
        _ap.config(essid=config.SETUP_AP_SSID, authmode=network.AUTH_OPEN)
    _setup[0] = True
    print("[WIFI] setup network", config.SETUP_AP_SSID, "at", _ap.ifconfig()[0])
    _thread.start_new_thread(_dns_loop, (_ap.ifconfig()[0],))


def _dns_loop(addr):
    """Answer every DNS query with our own address (captive portal).

    Phones check a known URL right after joining; when it resolves to us and
    does not return the expected reply, they open the setup page themselves.
    """
    ip_bytes = bytes(int(p) for p in addr.split("."))
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", 53))
    while _setup[0]:
        try:
            q, src = s.recvfrom(512)
            if len(q) < 12:
                continue
            # end of the question: QNAME labels up to the 0 byte, then type+class.
            # Anything after (e.g. an EDNS record) must not be echoed back.
            i = 12
            while i < len(q) and q[i]:
                i += q[i] + 1
            end = i + 5
            if end > len(q):
                continue
            # header: same id, response flags, 1 question, 1 answer
            r = q[:2] + b"\x81\x80\x00\x01\x00\x01\x00\x00\x00\x00"
            r += q[12:end]                                # echo the question
            r += b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04" + ip_bytes
            s.sendto(r, src)
        except Exception as e:
            print("[DNS]", e)
            utime.sleep_ms(200)
    s.close()
