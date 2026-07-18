import socket
import select
import ujson
import _thread
import utime

_HTML_PATH = "/static/index.html"
_status = "READY"
_follow = False         # follow mode on/off — mirrored to the UI toggle
_last_manual = [None]   # ticks_ms of the last manual drive command

# Status enum
S_READY      = "READY"
S_LISTENING  = "LISTENING"
S_THINKING   = "THINKING"
S_SPEAKING   = "SPEAKING"
S_TALE       = "TALE"
S_SONG       = "SONG"
S_DISCO      = "DISCO"
S_ANNOUNCE   = "ANNOUNCE"


def set_status(text):
    global _status
    _status = text


def set_follow(on):
    global _follow
    _follow = bool(on)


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
            while True:
                h = f.readline()
                if not h or h == b"\r\n":
                    break

            parts = line.split()
            path = parts[1] if len(parts) > 1 else "/"
            print("[WEB]", path)

            if path == "/" or path == "/index.html":
                self._serve_file(conn, _HTML_PATH, "text/html; charset=utf-8")

            elif path == "/status":
                self._json(conn, {"status": _status, "follow": _follow})

            elif path.startswith("/follow"):
                on = self._param(path, "on") == "1"
                self._json(conn, {"ok": True, "follow": on})
                # main loop owns the follower — it speaks before switching on
                self._set_pending(("follow", on), force=True)

            elif path == "/listen":
                self._json(conn, {"ok": True})
                self._set_pending(("trigger",))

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
                import storyteller
                storyteller.cancel()
                self._json(conn, {"ok": True})
                self._set_pending(("stop",), force=True)

            elif path == "/disco":
                self._json(conn, {"ok": True})
                self._set_pending(("disco",))

            elif path == "/stopdance":
                self._json(conn, {"ok": True})
                self._set_pending(("stopdance",))

            elif path.startswith("/servo"):
                if self._servos:
                    side  = self._param(path, "side")
                    angle = int(self._param(path, "angle") or 90)
                    if side == "right": self._servos.right.write(angle)
                    elif side == "left": self._servos.left.write(angle)
                self._json(conn, {"ok": True})

            elif path.startswith("/head"):
                if self._servos:
                    import config
                    d = self._param(path, "dir")
                    c = config.SERVO_NECK_CENTER
                    if d == "left":     self._servos.neck.write(c + 40)
                    elif d == "right":  self._servos.neck.write(c - 40)
                    elif d == "center": self._servos.neck.write(c)
                self._json(conn, {"ok": True})

            elif path.startswith("/motor"):
                action = self._param(path, "action")
                _last_manual[0] = utime.ticks_ms()
                if self._motors:
                    if action == "forward":
                        self._motors.forward()
                        if self._servos: self._servos.start_driving()
                    elif action == "backward": self._motors.backward()
                    elif action == "left":     self._motors.turn_left()
                    elif action == "right":    self._motors.turn_right()
                    elif action == "stop":
                        self._motors.stop()
                        if self._servos: self._servos.stop_driving()
                self._json(conn, {"ok": True})

            elif path == "/favicon.ico":
                conn.write(b"HTTP/1.1 204 No Content\r\nContent-Length: 0\r\n\r\n")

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
                    return v
        return ""
