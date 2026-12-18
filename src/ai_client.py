import ujson
import urequests
import config

_WHISPER_URL = "https://api.openai.com/v1/audio/transcriptions"
_CHAT_URL    = "https://api.openai.com/v1/chat/completions"
_TTS_URL     = "https://api.openai.com/v1/audio/speech"

_BOUNDARY = b"WallEBoundary42"


def _multipart(fields, file_name, file_bytes, file_type=b"audio/wav"):
    parts = bytearray()
    for name, value in fields.items():
        parts += (
            b"--" + _BOUNDARY + b"\r\n"
            b'Content-Disposition: form-data; name="' + name.encode() + b'"\r\n\r\n'
            + value.encode() + b"\r\n"
        )
    parts += (
        b"--" + _BOUNDARY + b"\r\n"
        b'Content-Disposition: form-data; name="file"; filename="' + file_name + b'"\r\n'
        b"Content-Type: " + file_type + b"\r\n\r\n"
        + file_bytes
        + b"\r\n--" + _BOUNDARY + b"--\r\n"
    )
    return bytes(parts)


def transcribe(wav_bytes):
    # language=uk and NO prompt. Tested 2026-11-14 with recorded phrases:
    # - any prompt gets echoed back on short audio — "Стоп" and "Їдь вперед"
    #   came back as the prompt text itself (the old prompt listed commands,
    #   so the robot then drove and danced through all of them);
    # - a Ukrainian prompt also translated English speech into Ukrainian;
    # - language=uk alone still returns English speech as English text, and
    #   Russian as Russian (the persona then answers in Ukrainian).
    body = _multipart({"model": config.STT_MODEL, "language": "uk"},
                      b"audio.wav", wav_bytes)
    resp = urequests.post(
        _WHISPER_URL,
        headers={
            "Authorization": "Bearer " + config.OPENAI_API_KEY,
            "Content-Type": "multipart/form-data; boundary=" + _BOUNDARY.decode(),
        },
        data=body,
    )
    text = ujson.loads(resp.content)["text"].strip()
    resp.close()
    return text


def _system():
    import persona
    return persona.SYSTEM


def _body(messages, max_tokens, model=None):
    """Request body with the right knobs for the model family.

    gpt-5.x are reasoning models: they take max_completion_tokens and
    reasoning_effort, and reject temperature. Reasoning is kept at the lowest
    level — on a voice robot every second of "thinking" is dead air.
    """
    model = model or config.LLM_MODEL
    b = {"model": model, "messages": messages}
    if model.startswith("gpt-5"):
        b["max_completion_tokens"] = max_tokens
        b["reasoning_effort"] = getattr(config, "LLM_REASONING", "none")
    else:
        b["max_tokens"] = max_tokens
        b["temperature"] = config.LLM_TEMPERATURE
    return b


def chat(user_text, history=None):
    messages = [{"role": "system", "content": _system()}]
    messages += list(history or [])
    messages.append({"role": "user", "content": user_text})

    # tales and songs come through here and must not be cut off mid-story
    payload = ujson.dumps(_body(messages, config.LLM_LONG_TOKENS)).encode("utf-8")
    resp = urequests.post(
        _CHAT_URL,
        headers={
            "Authorization": "Bearer " + config.OPENAI_API_KEY,
            "Content-Type": "application/json",
            "Content-Length": str(len(payload)),
        },
        data=payload,
    )
    result = ujson.loads(resp.content)
    resp.close()

    if "error" in result:
        raise RuntimeError(result["error"].get("message", str(result["error"])))
    reply = result["choices"][0]["message"]["content"].strip()
    history_out = list(history or [])
    history_out.append({"role": "user", "content": user_text})
    history_out.append({"role": "assistant", "content": reply})
    return reply, history_out


def chat_tools(user_text, history, tools, system_extra="", force_tool=False):
    """Like chat(), but GPT may also call a tool.

    Returns (reply, say, history, steps): `reply` is GPT's free text, `say`
    the short line it attached to a robot_actions call, `steps` the raw step
    list (validate with commands.clean).
    """
    messages = [{"role": "system", "content": _system() + system_extra}]
    messages += list(history or [])
    messages.append({"role": "user", "content": user_text})

    b = _body(messages, config.LLM_MAX_TOKENS,
              getattr(config, "CMD_MODEL", None) if force_tool else None)
    b["tools"] = tools
    # Never forced: forcing a tool call turned "розкажи про себе" in command
    # mode into a silent head-centre. CMD_EXTRA steers toward actions instead.
    b["tool_choice"] = "auto"
    payload = ujson.dumps(b).encode("utf-8")
    resp = urequests.post(
        _CHAT_URL,
        headers={
            "Authorization": "Bearer " + config.OPENAI_API_KEY,
            "Content-Type": "application/json",
            "Content-Length": str(len(payload)),
        },
        data=payload,
    )
    result = ujson.loads(resp.content)
    resp.close()

    if "error" in result:
        raise RuntimeError(result["error"].get("message", str(result["error"])))
    msg = result["choices"][0]["message"]
    reply = (msg.get("content") or "").strip()
    say = ""
    steps = []
    for tc in msg.get("tool_calls") or ():
        fn = tc.get("function") or {}
        if fn.get("name") != "robot_actions":
            continue
        try:
            args = ujson.loads(fn.get("arguments") or "{}")
        except ValueError:
            continue
        say = say or (args.get("say") or "").strip()
        steps += args.get("steps") or []

    history_out = list(history or [])
    history_out.append({"role": "user", "content": user_text})
    history_out.append({"role": "assistant", "content": reply or say or "(doing it)"})
    return reply, say, history_out, steps


def speak(text):
    payload = ujson.dumps({
        "model": config.TTS_MODEL,
        "voice": config.TTS_VOICE,
        "input": text,
        "response_format": "pcm",
    }).encode("utf-8")
    resp = urequests.post(
        _TTS_URL,
        headers={
            "Authorization": "Bearer " + config.OPENAI_API_KEY,
            "Content-Type": "application/json",
            "Content-Length": str(len(payload)),
        },
        data=payload,
    )
    wav = resp.content
    resp.close()
    return wav
