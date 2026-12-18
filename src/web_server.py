import socket
import select
import ujson
import _thread
import utime
import config

_HTML_PATH = "/static/index.html"
_status = "READY"
_follow = False         # follow mode on/off — mirrored to the UI toggle
_last_manual = [None]   # ticks_ms of the last manual drive command
_driving = [None]       # direction the web UI is currently holding, or None
_last_cm = [None]       # most recent distance reading, published to the UI


def _speeds():
    """(drive_duty, turn_duty) — fixed in config; the UI slider was removed."""
    return config.MOTOR_SPEED_FULL, config.MOTOR_SPEED_TURN

# Status enum
S_READY      = "READY"
S_LISTENING  = "LISTENING"
S_THINKING   = "THINKING"
S_SPEAKING   = "SPEAKING"
S_TALE       = "TALE"
S_SONG       = "SONG"
S_DISCO      = "DISCO"
S_ANNOUNCE   = "ANNOUNCE"
S_BLOCKED    = "BLOCKED"
S_DRIVING    = "DRIVING"   # moving on a voice command

_dialog = [False]          # hands-free listening wanted — cleared by /stop
_mode   = ["talk"]         # "talk" = free conversation, "cmd" = commands only


_detail = None          # short ASCII note for the OLED, e.g. which tale


def _cam_state():
    try:
        import camera
        return camera.state()
    except Exception:
        return None


def set_status(text, detail=None):
    """Set status and its detail together, so a stale detail never outlives
    the status it described."""
    global _status, _detail
    _detail = detail
    _status = text


def status():
    return _status


def detail():
    return _detail


def driving():
    """Direction the web UI is holding ('forward', 'left', …) or None."""
    return _driving[0]


def speeds():
    return _speeds()


def set_dialog(on):
    _dialog[0] = bool(on)


def dialog_active():
    return _dialog[0]


def dialog_mode():
    """'talk' / 'cmd' while hands-free listening is on, else None."""
    return _mode[0] if _dialog[0] else None


def _unquote(s):
    """URL-decode (%XX and +) — SSIDs can have spaces and Cyrillic."""
    s = s.replace("+", " ")
    if "%" not in s:
        return s
    out = bytearray()
    i = 0
    while i < len(s):
        if s[i] == "%" and i + 3 <= len(s):
            try:
                out.append(int(s[i + 1:i + 3], 16))
                i += 3
                continue
            except ValueError:
                pass
        out.extend(s[i].encode())
        i += 1
    try:
        return bytes(out).decode("utf-8")
    except UnicodeError:
        return s


def _reboot_soon():
    utime.sleep_ms(3000)          # let the reply reach the phone first
    import machine
    machine.reset()


def set_follow(on):
    global _follow
    _follow = bool(on)


def driving_forward():
    """True while the web UI is holding the forward button."""
    return _driving[0] == "forward"


def clear_driving():
    _driving[0] = None


def set_distance(cm):
    _last_cm[0] = None if cm is None else int(cm)


def manual_drive_recent(within_ms):
    """True if the web UI drove the motors within the last `within_ms`."""
    t = _last_manual[0]
    return t is not None and utime.ticks_diff(utime.ticks_ms(), t) < within_ms


class WebServer:
    def __init__(self, motors, on_trigger, on_content, servos=None):
        self._motors     = motors
        self._servos     = servos
        self._on_trigger = on_trigger
        self._on_content = on_content
        self._srv        = None
        self._pending    = None
        self._lock       = _thread.allocate_lock()

    def start(self):
        self._srv = socket.socket()
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.setblocking(False)
        self._srv.bind(("0.0.0.0", 80))
        self._srv.listen(2)
        print("[WEB] listening on port 80")
        _thread.start_new_thread(self._loop, ())

    def ready(self):
        set_status(S_READY)

    def pop_pending(self):
        with self._lock:
            p = self._pending
            self._pending = None
            return p

    def peek_pending(self):
        """Look at the pending action without taking it."""
        return self._pending

    def _interrupt(self, action):
        """A button pressed while he talks: cut the speech now and queue the
        action ahead of anything else, so it runs right after."""
        import storyteller
        storyteller.cancel()
        self._set_pending(action, force=True)

    def _panic(self):
        """Every Stop button: halt everything now, from the web thread — speech,
        motors, dance, and dialog/command listening. The main loop may be
        blocked in TTS or an HTTP call for seconds, so nothing here waits for it.
        The queued ("stop",) then tidies up there (follow off, servos home)."""
        import storyteller
        storyteller.cancel()
        _dialog[0] = False             # no going back to listening afterwards
        if self._motors:
            self._motors.cancel_dance()
            self._motors.stop()
        if self._servos:
            self._servos.cancel_dance()
        self._set_pending(("stop",), force=True)

    def _set_pending(self, action, force=False):
        with self._lock:
            if self._pending is None or force:
                self._pending = action

    def _loop(self):
        import utime
        while True:
            try:
                r, _, _ = select.select([self._srv], [], [], 0.05)
                if r:
                    conn, _ = self._srv.accept()
                    conn.setblocking(True)
                    self._handle(conn)
            except Exception as e:
                print("[WEB] loop error:", e)
                utime.sleep_ms(100)

    def _handle(self, conn):
        try:
            f = conn.makefile("rb")
            line = f.readline().decode().strip()
            length = 0
            while True:
                h = f.readline()
                if not h or h == b"\r\n":
                    break
                if h.lower().startswith(b"content-length:"):
                    length = int(h.split(b":", 1)[1].strip() or 0)
            # POST body (Wi-Fi password travels here, never in the URL)
            body = f.read(min(length, 1024)) if length else b""

            parts = line.split()
            path = parts[1] if len(parts) > 1 else "/"
            print("[WEB]", path.split("?")[0] if path.startswith("/wifi") else path)

            if path == "/" or path == "/index.html":
                self._serve_file(conn, _HTML_PATH, "text/html; charset=utf-8")

            elif path == "/manifest.json":   # "add to home screen" opens full screen
                self._serve_file(conn, "/static/manifest.json", "application/manifest+json")

            elif path == "/icon.svg":
                self._serve_file(conn, "/static/icon.svg", "image/svg+xml")

            elif path.startswith("/wifi"):
                self._wifi(conn, path, body)

            elif path == "/status":
                self._json(conn, {"status": _status, "follow": _follow,
                                  "cm": -1 if _last_cm[0] is None else _last_cm[0],
                                  "mic": config.ENABLE_MIC,
                                  "dialog": _dialog[0],
                                  "mode": _mode[0] if _dialog[0] else None,
                                  "cam": _cam_state()})

            elif path.startswith("/cam"):
                import camera
                on = self._param(path, "on")
                fl = self._param(path, "flash")
                if on:
                    camera.set_on(on == "1")
                if fl:
                    camera.flash(int(fl) if fl.isdigit() else 0)
                self._json(conn, {"ok": True, "cam": _cam_state()})

            elif path.startswith("/follow"):
                on = self._param(path, "on") == "1"
                self._json(conn, {"ok": True, "follow": on})
                # main loop owns the follower — it speaks before switching on
                self._interrupt(("follow", on))

            elif path == "/listen":
                # Still answers 200 with the mic disabled — an older cached page
                # may keep the talk button, and a hard error there reads as a
                # broken robot rather than a switched-off feature.
                self._json(conn, {"ok": True, "mic": config.ENABLE_MIC})
                if config.ENABLE_MIC:
                    self._interrupt(("trigger",))

            elif path.startswith("/dialog"):
                on = self._param(path, "on") == "1" and config.ENABLE_MIC
                if on:
                    _mode[0] = "cmd" if self._param(path, "mode") == "cmd" else "talk"
                self._json(conn, {"ok": True, "dialog": on})
                if on:
                    _dialog[0] = True      # main loop's dialog checks this flag
                    self._interrupt(("dialog",))
                else:
                    self._panic()          # РОЗМОВА's Стоп stops everything too

            elif path.startswith("/tale"):
                import storyteller
                storyteller.cancel()
                key = self._param(path, "key")
                self._json(conn, {"ok": True})
                self._set_pending(("content", "tale", key), force=True)

            elif path.startswith("/song"):
                import storyteller
                storyteller.cancel()
                key = self._param(path, "key")
                self._json(conn, {"ok": True})
                self._set_pending(("content", "song", key), force=True)

            elif path == "/stop":
                self._json(conn, {"ok": True})
                self._panic()

            elif path == "/say":
                # "Скажи це": the text travels in the POST body (UTF-8)
                text = body.decode("utf-8", "ignore").strip()[:config.SAY_MAX_CHARS]
                if text:
                    self._json(conn, {"ok": True})
                    self._interrupt(("say", text))
                else:
                    self._json(conn, {"ok": False, "error": "empty"})

            elif path == "/disco":
                self._json(conn, {"ok": True})
                self._interrupt(("disco",))

            elif path == "/stopdance":
                self._json(conn, {"ok": True})
                self._panic()              # the dance's Стоп is a full stop too

            elif path.startswith("/head"):
                if self._servos:
                    # no `import config` here — a local import makes `config`
                    # local to all of _handle and broke /status and /listen
                    d = self._param(path, "dir")
                    c = config.SERVO_NECK_CENTER
                    t = getattr(config, "SERVO_NECK_TURN", 80)
                    if d == "left":     self._servos.neck.write(c + t)
                    elif d == "right":  self._servos.neck.write(c - t)
                    elif d == "center": self._servos.neck.write(c)
                self._json(conn, {"ok": True})

            elif path.startswith("/drive"):
                # round joystick: x = turn, y = speed, -100..100, repeated ~10x/s
                try:
                    x = int(self._param(path, "x") or 0)
                    y = int(self._param(path, "y") or 0)
                except ValueError:
                    x = y = 0
                _last_manual[0] = utime.ticks_ms()
                if (_status == S_BLOCKED and y > 0
                        and getattr(config, "FORWARD_GUARD_MANUAL", False)):
                    y = 0                   # obstacle ahead: turning and reversing only
                if self._motors:
                    if x == 0 and y == 0:
                        self._motors.stop()
                        _driving[0] = None
                    else:
                        r, l = self._motors.mix(x, y)
                        # both tracks forward = the obstacle guard watches it
                        _driving[0] = "forward" if (r > 0 and l > 0) else "joy"
                self._json(conn, {"ok": True})

            elif path.startswith("/motor"):
                action = self._param(path, "action")
                _last_manual[0] = utime.ticks_ms()

                # Drive straight away — the obstacle guard runs continuously in
                # the main loop while forward is held, rather than as a
                # pre-flight check that refuses to start on one bad ping.
                _driving[0] = None if action == "stop" else action
                if self._motors:
                    fwd_duty, turn_duty = _speeds()
                    if action == "forward":
                        self._motors.forward(fwd_duty)
                        if self._servos: self._servos.start_driving()
                    elif action == "backward": self._motors.backward(fwd_duty)
                    elif action == "left":     self._motors.turn_left(turn_duty, wait=False)
                    elif action == "right":    self._motors.turn_right(turn_duty, wait=False)
                    elif action == "stop":
                        self._motors.stop()
                        if self._servos: self._servos.stop_driving()
                self._json(conn, {"ok": True})

            elif path == "/favicon.ico":
                conn.write(b"HTTP/1.1 204 No Content\r\nContent-Length: 0\r\n\r\n")

            else:
                import wifi_manager
                if wifi_manager.in_setup():
                    # captive portal: phones probe URLs like /generate_204 after
                    # joining; sending them to the page makes it pop up by itself
                    conn.write(b"HTTP/1.1 302 Found\r\nLocation: http://" +
                               wifi_manager.ip().encode() +
                               b"/\r\nContent-Length: 0\r\n\r\n")
                else:
                    conn.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")

        except OSError as e:
            if e.args[0] not in (104, 32):
                print("[WEB] handle error:", e)
        except Exception as e:
            print("[WEB] handle error:", e)
        finally:
            try:
                conn.close()
            except:
                pass

    def _json(self, conn, obj):
        body = ujson.dumps(obj).encode()
        conn.write(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: application/json\r\n"
            b"Access-Control-Allow-Origin: *\r\n"
            b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n"
            + body
        )

    def _serve_file(self, conn, path, ctype):
        try:
            with open(path, "rb") as f:
                body = f.read()
            conn.write(
                ("HTTP/1.1 200 OK\r\nContent-Type: " + ctype +
                 "\r\nContent-Length: " + str(len(body)) +
                 "\r\nConnection: close\r\n\r\n").encode()
                + body
            )
        except OSError:
            conn.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")

    def _param(self, path, key):
        if "?" not in path:
            return ""
        query = path.split("?", 1)[1]
        for part in query.split("&"):
            if "=" in part:
                k, v = part.split("=", 1)
                if k == key:
                    return _unquote(v)
        return ""

    def _wifi(self, conn, path, body):
        """Wi-Fi setup API — used by the Wi-Fi section of the page."""
        import wifi_manager as wm
        route = path.split("?")[0]
        if route == "/wifi":
            self._json(conn, {"connected": wm.connected(), "ssid": wm.ssid(),
                              "ip": wm.ip(), "setup": wm.in_setup(),
                              "saved": [n["ssid"] for n in wm.saved()],
                              "error": wm.last_error()})
        elif route == "/wifi/scan":
            self._json(conn, {"networks": wm.scan()})
        elif route == "/wifi/forget":
            wm.forget(self._param(path, "ssid"))
            self._json(conn, {"ok": True})
        elif route == "/wifi/join":
            try:
                req = ujson.loads(body or b"{}")
            except ValueError:
                req = {}
            ssid = (req.get("ssid") or "").strip()
            if not ssid:
                self._json(conn, {"ok": False, "error": "no network name"})
                return
            ok = wm.join(ssid, req.get("password") or "")
            self._json(conn, {"ok": ok, "ip": wm.ip() if ok else "",
                              "error": "" if ok else wm.last_error()})
            if ok and wm.in_setup():
                # joined from the setup network: restart into normal mode
                _thread.start_new_thread(_reboot_soon, ())
        else:
            conn.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")
