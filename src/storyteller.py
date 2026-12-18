import tts_stream
import gc

_cancel = [False]

def cancel():
    _cancel[0] = True
    tts_stream.abort[0] = True      # also cut the chunk that is playing now

def reset():
    _cancel[0] = False
    tts_stream.abort[0] = False

def _sentences(text):
    text = text.replace("...", "…")
    buf = ""
    for ch in text:
        buf += ch
        if ch in ".!?…" and len(buf) > 1:
            s = buf.strip()
            if s:
                yield s
            buf = ""
    if buf.strip():
        yield buf.strip()


def _tts_chunks(text, max_chars=700):
    chunk = ""
    for sentence in _sentences(text):
        if len(sentence) > max_chars:
            parts = [p.strip() for p in sentence.split(",") if p.strip()]
            for part in parts:
                if len(chunk) + len(part) + 2 > max_chars:
                    if chunk:
                        yield chunk.strip()
                    chunk = part + ", "
                else:
                    chunk += part + ", "
        elif len(chunk) + len(sentence) + 1 > max_chars:
            if chunk:
                yield chunk.strip()
            chunk = sentence + " "
        else:
            chunk += sentence + " "
    if chunk.strip():
        yield chunk.strip()


def tell_text(text):
    reset()
    for chunk in _tts_chunks(text):
        if _cancel[0]:
            print("Storyteller: cancelled")
            return False
        print("TTS chunk:", len(chunk), "chars")
        for attempt in range(3):
            gc.collect()
            try:
                tts_stream.speak_stream(chunk)
                break
            except Exception as e:
                print("TTS error (attempt", attempt + 1, "):", e)
                if attempt == 2:
                    return False
    return True


def tell(path, style=None, max_chars=1400):
    """Read a text file aloud, word for word — no GPT, nothing invented.

    `style` is a (model, voice, instructions) tuple for an expressive voice.
    Bigger chunks than for chat: each chunk is a fresh TLS request, and on the
    ESP32 that is an audible ~1 s gap, so fewer chunks = fewer pauses.
    """
    print("Storyteller: reading", path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        print("File not found:", path)
        return False

    reset()
    for i, chunk in enumerate(_tts_chunks(text, max_chars)):
        if _cancel[0]:
            print("Storyteller: cancelled")
            return False
        print("TTS chunk:", len(chunk), "chars")
        for attempt in range(3):
            gc.collect()
            try:
                tts_stream.speak_stream(chunk, style)
                break
            except Exception as e:
                print("TTS error (attempt", attempt + 1, "):", e)
                if attempt == 2:
                    return False
    return True
