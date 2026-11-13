"""Stream TTS PCM audio directly to I2S without buffering the full response."""
import socket
import ssl
import struct
import utime
import micropython
from machine import I2S, Pin
import config

_HOST = "api.openai.com"
_PORT = 443
_CHUNK = 1024
_IBUF = 65536       # I2S DMA buffer — survives network gaps
# Audio collected before playback starts. Was 64 KB (1.4 s) — a whole short
# reply often fit inside it, so nothing played until the download finished.
_PREBUFFER = 65536  # ~1.4 s. Tried 16 KB (0.34 s) for faster replies — the stream
                    # then ran dry in bursts and the speaker crackled. Keep 64 KB.
_addr = None  # cached DNS


def _i2s():
    return I2S(
        1,
        sck=Pin(config.SPK_BCK),
        ws=Pin(config.SPK_WS),
        sd=Pin(config.SPK_DATA),
        mode=I2S.TX,
        bits=config.SPK_BITS,
        format=I2S.MONO,
        rate=config.SPK_SAMPLE_RATE,
        ibuf=_IBUF,
    )


# Set by storyteller.cancel() (the web Stop button, from the web thread) to cut
# playback mid-stream. Without it Stop only took effect between text chunks —
# up to a minute of a tale kept playing after the button.
abort = [False]

# Loudness of the reply, one byte per _SLICE bytes of audio, for the status LED.
# _t0 = when playback started; the slice playing now is elapsed time x rate,
# so the LED follows what is heard, not what was just downloaded.
_SLICE = 512
_lv = bytearray()
_t0 = [0]
_BPS = config.SPK_SAMPLE_RATE * 2     # bytes per second, 16-bit mono


@micropython.viper
def _peak(buf, n: int) -> int:
    # peak of every 4th sample — n is the sample count; enough for a level meter
    p = ptr16(buf)
    m = 0
    i = 0
    while i < n:
        v = p[i]
        if v & 0x8000:
            v = 0x10000 - v
        if v > m:
            m = v
        i += 4
    return m


# Output volume, Q8 (256 = as delivered). Lowered because the amp distorts
# above about -15 dBFS on this robot's supply (sine test 2026-11-13: -20 dBFS
# clean, -12 dBFS hoarse) and speech peaks at about -6 dBFS. Raise
# config.SPK_VOLUME back toward 1.0 once the amp's 5 V supply is fixed.
_VOL = int(getattr(config, "SPK_VOLUME", 1.0) * 256)


@micropython.viper
def _scale(buf, n: int, g: int):
    # n 16-bit samples in place, times g/256 — g <= 256 so it never clips
    p = ptr16(buf)
    for i in range(n):
        v = p[i]
        if v & 0x8000:
            v = v - 0x10000
        p[i] = ((v * g) >> 8) & 0xFFFF


def level():
    """Loudness (0..255) of the audio playing right now; 0 when silent."""
    t0 = _t0[0]
    if not t0:
        return 0
    i = utime.ticks_diff(utime.ticks_ms(), t0) * _BPS // 1000 // _SLICE
    lv = _lv
    return lv[i] if 0 <= i < len(lv) else 0


def _send_request(sock, text, style=None):
    import ujson
    req = {
        "model": config.TTS_MODEL,
        "voice": config.TTS_VOICE,
        "input": text,
        "response_format": "pcm",
    }
    if style:
        # style = (model, voice, instructions): an expressive voice for tales.
        # Only gpt-4o-mini-tts takes `instructions` — the acting direction.
        req["model"], req["voice"], req["instructions"] = style
    body = ujson.dumps(req).encode("utf-8")
    auth = ("Bearer " + config.OPENAI_API_KEY).encode()
    request = (
        b"POST /v1/audio/speech HTTP/1.1\r\n"
        b"Host: api.openai.com\r\n"
        b"Authorization: " + auth + b"\r\n"
        b"Content-Type: application/json\r\n"
        b"Content-Length: " + str(len(body)).encode() + b"\r\n"
        b"Connection: close\r\n\r\n"
        + body
    )
    sock.write(request)


def _skip_headers(sock):
    """Read HTTP headers. Raises on non-200. Returns True if chunked."""
    chunked = False
    status = 200
    first = True
    while True:
        line = b""
        while not line.endswith(b"\r\n"):
            line += sock.read(1)
        if first:
            parts = line.split()
            status = int(parts[1]) if len(parts) >= 2 else 0
            first = False
        if line == b"\r\n":
            break
        if b"chunked" in line.lower():
            chunked = True
    if status != 200:
        body = sock.read(512)
        raise RuntimeError("TTS HTTP " + str(status) + ": " + str(body))
    return chunked


def _read_chunk_size(sock):
    line = b""
    while not line.endswith(b"\r\n"):
        line += sock.read(1)
    return int(line.strip(), 16)


def speak_stream(text, style=None):
    print("[TTS] streaming", len(text), "chars")

    import gc; gc.collect()
    print("[TTS] free mem:", gc.mem_free())

    sd_pin = Pin(config.SPK_SD, Pin.OUT)
    sd_pin.value(1)
    spk = _i2s()
    print("[TTS] i2s ok")

    global _addr
    if _addr is None:
        print("[TTS] dns...")
        _addr = socket.getaddrinfo(_HOST, _PORT)[0][-1]
    print("[TTS] connecting...")
    raw = socket.socket()
    raw.settimeout(15)
    raw.connect(_addr)
    print("[TTS] ssl...")
    sock = ssl.wrap_socket(raw, server_hostname=_HOST)
    print("[TTS] sending request...")

    try:
        _send_request(sock, text, style)
        print("[TTS] reading headers...")
        chunked = _skip_headers(sock)
        print("[TTS] streaming audio...")

        buf = bytearray(_CHUNK)
        mv  = memoryview(buf)

        # collect prebuffer before starting playback
        prebuf = bytearray()
        started = False
        played_bytes = 0
        got = 0          # bytes received so far, for the LED level slices
        _lv[:] = b""
        odd = b""        # half a sample left over from the previous read

        def _play_chunk(data):
            nonlocal prebuf, started, played_bytes, got, odd
            if _VOL < 256:
                data = bytearray(odd + data) if odd else bytearray(data)
                if len(data) & 1:
                    odd = data[-1:]
                    data = data[:-1]
                else:
                    odd = b""
            n = (got + len(data)) // _SLICE - got // _SLICE
            if n:
                # speech peaks ~16000 → full brightness
                v = min(255, _peak(data, len(data) >> 1) >> 6)
                _lv.extend(bytes((v,)) * n)
            got += len(data)
            if _VOL < 256:
                _scale(data, len(data) >> 1, _VOL)
            if started:
                spk.write(data)
                played_bytes += len(data)
            else:
                prebuf += data
                if len(prebuf) >= _PREBUFFER:
                    _t0[0] = utime.ticks_ms() or 1
                    spk.write(prebuf)
                    played_bytes += len(prebuf)
                    prebuf = bytearray()
                    started = True

        if chunked:
            while not abort[0]:
                size = _read_chunk_size(sock)
                if size == 0:
                    break
                remaining = size
                while remaining > 0 and not abort[0]:
                    to_read = min(remaining, _CHUNK)
                    data = sock.read(to_read)
                    if not data:
                        break
                    _play_chunk(data)
                    remaining -= len(data)
                sock.read(2)
        else:
            while not abort[0]:
                data = sock.read(_CHUNK)
                if not data:
                    break
                _play_chunk(data)

        if abort[0]:
            # Stop pressed: drop what is queued instead of playing it out
            print("[TTS] aborted")
            prebuf = bytearray()
            played_bytes = 0
        # flush remaining prebuffer (short responses may never hit _PREBUFFER)
        if prebuf:
            if not _t0[0]:
                _t0[0] = utime.ticks_ms() or 1
            spk.write(prebuf)

        # wait for I2S DMA to finish playing before deinit. write() blocks
        # until data is in the DMA buffer, so at most one buffer's worth is
        # still queued — not the whole reply. Sleeping for the full duration
        # (as before) added the reply's length again as dead air every time.
        queued = min(played_bytes + len(prebuf), _IBUF)
        utime.sleep_ms(queued * 1000 // (config.SPK_SAMPLE_RATE * 2) + 150)

    finally:
        _t0[0] = 0
        sock.close()
        raw.close()
        spk.deinit()
        sd_pin.value(0)
        print("[TTS] stream done")
