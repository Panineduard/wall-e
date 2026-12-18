"""Which language Wall-E is speaking: Ukrainian or English, nothing else.

GPT replies in the language it is spoken to (see persona.LANGUAGE). This module
covers the fixed lines the robot says on its own — greetings, goodbyes,
warnings — so they follow the language of the last thing someone said.
Ukrainian is the default and also the answer to any other language.

The Ukrainian lines live in config.py (so they can be tuned on the robot); the
English ones are here.
"""
import config

_lang = ["uk"]

EN = {
    "DIALOG_GREETING":     "Let's talk! I'm listening.",
    "DIALOG_BYE":          "Okay, let's talk later. Call me if you need me!",
    "CMD_GREETING":        "Ready for commands!",
    "FOLLOW_GREETING":     "Coming to find you!",
    "FOLLOW_FOUND_PHRASE": "Found you!",
    "BLOCKED_PHRASE":      "Careful! Something is in front of me.",
    "DANCE_OUTRO":         "So, how did you like my dance moves?",
}
UK = {
    "DANCE_OUTRO": "Ну як тобі мої танцювальні рухи?",
}


def note(text):
    """Remember the language of what someone just said. Mostly Latin letters
    means English; anything with more Cyrillic (Ukrainian, or Russian, which is
    answered in Ukrainian) means Ukrainian. Too few letters: keep the current."""
    latin = cyr = 0
    for ch in text:
        o = ord(ch)
        if 0x0400 <= o <= 0x04FF:
            cyr += 1
        elif ("a" <= ch <= "z") or ("A" <= ch <= "Z"):
            latin += 1
    if latin + cyr >= 3:
        _lang[0] = "en" if latin > cyr else "uk"


def current():
    return _lang[0]


def phrase(name):
    """A fixed line in the current language."""
    if _lang[0] == "en" and name in EN:
        return EN[name]
    return getattr(config, name, None) or UK.get(name) or EN.get(name, "")
