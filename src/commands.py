"""Voice commands — the tool GPT can call to make Wall-E actually do things.

GPT gets one tool, `robot_actions`, taking a list of steps, so a phrase like
"проїдь трохи вперед і потанцюй" becomes two steps run in order. Anything
that is not a command it just answers in words, as before.

main.py owns the hardware and runs the steps; this module only describes them
and cleans up whatever GPT sent back, since its arguments are untrusted input.
"""
import config

ACTIONS = (
    "forward", "backward", "left", "right", "stop",
    "head_left", "head_right", "head_center",
    "dance", "tale", "song", "follow_on", "follow_off", "end_dialog",
)
TALES = ("sirko", "kolobok", "ivasyk")
SONGS = ("smarahdove_nebo",)

SYSTEM_EXTRA = """
You control your body through the robot_actions tool. If the person asks you to
DO something physical (drive, turn, stop, look, dance, follow them), call
robot_actions. For conversation on any topic, just answer in words.
Move ONLY on a clear, understandable request. If the phrase is nonsense, cut
off, sounds like noise or like someone else's conversation, do nothing with
your body; at most ask them to repeat.
Turns: degrees (90 = a quarter turn). Forward/backward: seconds (1 s = a bit).
Recorded tales: sirko (Сірко), kolobok (Колобок), ivasyk (Івасик-Телесик); song:
smarahdove_nebo (Смарагдове небо). They are recorded in Ukrainian. Use the
tale/song steps ONLY when the person asks for exactly those. Any other story,
tale, poem, joke or explanation you tell yourself, in words.
If the person says goodbye or that the conversation is over, add an end_dialog
step."""

TOOLS = [{
    "type": "function",
    "function": {
        "name": "robot_actions",
        "description": "Perform the robot's physical actions in order.",
        "parameters": {
            "type": "object",
            "properties": {
                "say": {
                    "type": "string",
                    "description": "A short phrase before acting, in the language of the conversation, e.g. 'Їду вперед!' or 'Driving forward!'",
                },
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "action":  {"type": "string", "enum": list(ACTIONS)},
                            "seconds": {"type": "number", "description": "for forward/backward"},
                            "degrees": {"type": "number", "description": "for left/right"},
                            "key":     {"type": "string", "enum": list(TALES + SONGS),
                                        "description": "for tale/song"},
                        },
                        "required": ["action"],
                    },
                },
            },
            "required": ["say", "steps"],
        },
    },
}]


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def clean(steps):
    """Validate GPT's steps: drop unknown actions, clamp durations, cap count."""
    out = []
    for s in steps or ():
        if not isinstance(s, dict):
            continue
        a = s.get("action")
        if a not in ACTIONS:
            continue
        step = {"action": a}
        if a in ("forward", "backward"):
            sec = _num(s.get("seconds"), 1.0)
            step["ms"] = int(max(0.2, min(config.VOICE_DRIVE_MAX_S, sec)) * 1000)
        elif a in ("left", "right"):
            deg = _num(s.get("degrees"), 90)
            deg = max(10, min(360, abs(deg)))
            step["ms"] = int(deg * config.VOICE_TURN_90_MS / 90)
        elif a == "tale":
            if s.get("key") not in TALES:
                continue            # not a built-in tale — GPT tells it itself
            step["key"] = s.get("key")
        elif a == "song":
            step["key"] = SONGS[0]
        out.append(step)
        if len(out) >= config.VOICE_MAX_STEPS:
            break
    return out


CMD_EXTRA = """
COMMAND MODE: the person drives you by voice. Every request for an action
becomes robot_actions steps right away, as precisely as possible, with no extra
words (say: 1–3 words). Read vague requests as movement: "come to me" /
"під'їдь до мене" -> forward, "spin around" / "покрутись" -> left 360,
"show what you can do" / "покажи, що вмієш" -> dance. If it is a question or a
request to tell something (e.g. "tell me about yourself" / "розкажи про себе"),
give a short spoken answer, 1–2 sentences, without the tool."""


# ── noise filter ─────────────────────────────────────────────────────────────
# Speech recognisers fed silence or a click return stock phrases learned from
# video subtitles. Acting on those made the robot drive "by itself".
_HALLUCINATIONS = ("субтитр", "дякую за перегляд", "дякуємо за перегляд",
                   "підписуйтесь", "підписуйтеся", "продовження слідує",
                   "amara", "редактор субтитрів", "до зустрічі", "thank you for watching",
                   "thanks for watching", "subtitles by", "please subscribe",
                   # echoes of the STT prompts (ai_client.transcribe), old and new
                   "розмова українською з маленьким роботом",
                   "валлі — маленький робот", "wall-e is a small robot")


def is_noise(text):
    """True if a transcript is almost certainly not something someone said."""
    if not text:
        return True
    t = _lower(text)
    # MicroPython's isalpha() only knows ASCII — count Cyrillic explicitly,
    # or every Ukrainian phrase would score 0 letters and be dropped as noise
    letters = sum(1 for ch in t if ch.isalpha() or 0x0400 <= ord(ch) <= 0x04FF)
    if letters < 2:
        return True
    if any(h in t for h in _HALLUCINATIONS):
        return True
    # A list of four or more different moves is the recognizer echoing a
    # command list (its old prompt), not a person — nobody says
    # "вперед, назад, ліворуч, праворуч, стоп, потанцюй" as one request.
    acts = set()
    for w in t.replace(",", " ").replace(".", " ").split():
        for prefixes, action in _KEYS:
            if any(w.startswith(p) for p in prefixes):
                acts.add(action)
    return len(acts) >= 4


# ── fast path ────────────────────────────────────────────────────────────────
# Short, plain commands are matched right here on the board, skipping the GPT
# round trip (~2–3 s on the ESP32's TLS). Anything longer, any question, or any
# phrase with more than one unknown word goes to GPT as before, so ordinary
# conversation that happens to contain "вперед" is not hijacked.
_KEYS = (
    # (word prefixes, action)
    (("стоп", "зупин", "стій", "стiй", "хвати", "stop", "halt", "freeze"), "stop"),
    (("вперед", "уперед", "прям", "forward", "ahead", "straight"), "forward"),
    (("назад", "back", "reverse"), "backward"),
    (("ліворуч", "вліво", "наліво", "лiворуч", "left"), "left"),
    (("праворуч", "вправо", "направо", "right"), "right"),
    (("розверн", "around"), "around"),
    (("танц", "потанц", "диско", "danc", "disco", "boogie"), "dance"),
    (("слідкуй", "слідуй", "переслід", "follow"), "follow_on"),
)
_FILLER = set("""валлі воллі валі уоллі робот будь ласка давай ну і й та а потім
ще трохи трошки швидко повільно їдь поїдь їхай поїхали рушай рухайся рушайся
поверни повернись повертай крутись їдемо поїдемо можеш можна мені за мною мене
голову голова головою подивись глянь дивись подивися зроби будь-ласка
wall e walle wally robot please go drive move turn the a and then now let's lets
come can you me your head look little bit slightly quick quickly slow slowly
just ok okay hey""".split())
_HEAD = ("голов", "подив", "глянь", "дивис", "head", "look")
_LITTLE = ("трохи", "трошки", "little", "bit", "slightly")
_MORE = ("далі", "довго", "багато", "сильно", "more", "far", "long")


def _match(word):
    for prefixes, action in _KEYS:
        for p in prefixes:
            if word.startswith(p):
                return action
    return None


_UPPER_EXTRA = {"І": "і", "Ї": "ї", "Є": "є", "Ґ": "ґ", "Ё": "ё"}


def _lower(text):
    """str.lower() that also handles Cyrillic — MicroPython's only does ASCII,
    so on the board "Вперед" (what Whisper writes) never matched "вперед"."""
    out = []
    for ch in text:
        o = ord(ch)
        if 0x0410 <= o <= 0x042F:
            ch = chr(o + 0x20)
        else:
            ch = _UPPER_EXTRA.get(ch, ch)
        out.append(ch)
    return "".join(out).lower()


def quick(text):
    """Steps for a short plain command, or None to let GPT handle it."""
    if not text or "?" in text:
        return None
    t = _lower(text)
    for ch in ",.!;:—-–\"'«»":
        t = t.replace(ch, " ")
    words = t.split()
    if not words or len(words) > 7:
        return None
    head = any(w.startswith(_HEAD) for w in words)
    sec = 1.0
    if any(w in _LITTLE for w in words):
        sec = 0.6
    elif any(w in _MORE for w in words):
        sec = 2.0
    steps, unknown = [], 0
    for w in words:
        a = _match(w)
        if a is None:
            if w not in _FILLER and not w.startswith(_MORE):
                unknown += 1
            continue
        if a in ("left", "right") and head:
            steps.append({"action": "head_" + a})
        elif a in ("forward", "backward"):
            steps.append({"action": a, "seconds": sec})
        elif a in ("left", "right"):
            steps.append({"action": a, "degrees": 90})
        elif a == "around":
            steps.append({"action": "left", "degrees": 180})
        else:
            steps.append({"action": a})
    if not steps or unknown:       # any word we do not know → let GPT read it
        return None
    return clean(steps)
