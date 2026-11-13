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
Ти керуєш своїм тілом через інструмент robot_actions. Якщо людина просить щось
ЗРОБИТИ фізично (їхати, повернути, зупинитись, подивитись, танцювати, слідувати
за нею) — виклич robot_actions. Розмова на будь-яку тему — просто відповідай словами.
Рухайся ЛИШЕ на чітке, зрозуміле прохання. Якщо фраза безглузда, обірвана, схожа
на шум чи на чужу розмову — нічого не роби з тілом, максимум попроси повторити.
Поворот: degrees (90 = чверть оберту). Рух вперед/назад: seconds (1 с ≈ трохи).
Записані казки: sirko (Сірко), kolobok (Колобок), ivasyk (Івасик-Телесик); пісня:
smarahdove_nebo (Смарагдове небо). Кроки tale/song — ЛИШЕ коли просять саме їх.
Будь-яку іншу історію, казку, вірш, жарт чи пояснення розповідай сам, словами.
Якщо людина прощається чи каже, що розмову закінчено — додай крок end_dialog."""

TOOLS = [{
    "type": "function",
    "function": {
        "name": "robot_actions",
        "description": "Виконати фізичні дії робота по черзі.",
        "parameters": {
            "type": "object",
            "properties": {
                "say": {
                    "type": "string",
                    "description": "Коротка фраза українською перед виконанням, напр. 'Їду вперед!'",
                },
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "action":  {"type": "string", "enum": list(ACTIONS)},
                            "seconds": {"type": "number", "description": "для forward/backward"},
                            "degrees": {"type": "number", "description": "для left/right"},
                            "key":     {"type": "string", "enum": list(TALES + SONGS),
                                        "description": "для tale/song"},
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
РЕЖИМ КОМАНД: людина керує тобою голосом. Кожне прохання про дію — одразу кроки
robot_actions, якомога точніше, без зайвих слів (say: 1–3 слова). Розмиті прохання
тлумач як рух: "під'їдь до мене" → forward, "покрутись" → left 360,
"покажи, що вмієш" → dance. Якщо це питання чи прохання розповісти (наприклад,
"розкажи про себе") — коротка відповідь словами, 1–2 речення, без інструмента."""


# ── noise filter ─────────────────────────────────────────────────────────────
# Speech recognisers fed silence or a click return stock phrases learned from
# video subtitles. Acting on those made the robot drive "by itself".
_HALLUCINATIONS = ("субтитр", "дякую за перегляд", "дякуємо за перегляд",
                   "підписуйтесь", "підписуйтеся", "продовження слідує",
                   "amara", "редактор субтитрів", "до зустрічі", "thank you for watching")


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
    return any(h in t for h in _HALLUCINATIONS)


# ── fast path ────────────────────────────────────────────────────────────────
# Short, plain commands are matched right here on the board, skipping the GPT
# round trip (~2–3 s on the ESP32's TLS). Anything longer, any question, or any
# phrase with more than one unknown word goes to GPT as before, so ordinary
# conversation that happens to contain "вперед" is not hijacked.
_KEYS = (
    # (word prefixes, action)
    (("стоп", "зупин", "стій", "стiй", "хвати"), "stop"),
    (("вперед", "уперед", "прям"), "forward"),
    (("назад",), "backward"),
    (("ліворуч", "вліво", "наліво", "лiворуч"), "left"),
    (("праворуч", "вправо", "направо"), "right"),
    (("розверн",), "around"),
    (("танц", "потанц", "диско"), "dance"),
    (("слідкуй", "слідуй", "переслід"), "follow_on"),
)
_FILLER = set("""валлі воллі валі уоллі робот будь ласка давай ну і й та а потім
ще трохи трошки швидко повільно їдь поїдь їхай поїхали рушай рухайся рушайся
поверни повернись повертай крутись їдемо поїдемо можеш можна мені за мною мене
голову голова головою подивись глянь дивись подивися зроби будь-ласка""".split())
_HEAD = ("голов", "подив", "глянь", "дивис")
_LITTLE = ("трохи", "трошки")
_MORE = ("далі", "довго", "багато", "сильно")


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
