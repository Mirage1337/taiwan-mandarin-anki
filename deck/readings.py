"""Pinyin parsing and pinyin -> zhuyin conversion.

Pinyin is written with tone marks; an unmarked syllable is a neutral tone (tone 5),
as in TBCL (爸爸 = bàba). Words are separated by spaces; an apostrophe or hyphen
separates syllables inside a word.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}
UNMARK = {m: (v, t + 1) for v, ms in MARKS.items() for t, m in enumerate(ms)}

INITIALS = ["zh", "ch", "sh", "b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x", "r",
            "z", "c", "s"]
FINALS_AFTER_INITIAL = ["a", "o", "e", "ai", "ei", "ao", "ou", "an", "en", "ang", "eng", "ong", "i", "ia",
                        "ie", "iao", "iu", "ian", "in", "iang", "ing", "iong", "u", "ua", "uo", "uai", "ui",
                        "uan", "un", "uang", "ü", "üe", "ue"]
ZERO_INITIAL = ["a", "o", "e", "ê", "ai", "ei", "ao", "ou", "an", "en", "ang", "eng", "er",
                "yi", "ya", "yo", "ye", "yai", "yao", "you", "yan", "yin", "yang", "ying", "yong",
                "wu", "wa", "wo", "wai", "wei", "wan", "wen", "wang", "weng", "yu", "yue", "yuan", "yun"]
JQX_FINALS = ["i", "ia", "ie", "iao", "iu", "ian", "in", "iang", "ing", "iong", "u", "ue", "uan", "un"]
VALID = set(ZERO_INITIAL) | {
    i + f for i in INITIALS for f in (JQX_FINALS if i in ("j", "q", "x") else FINALS_AFTER_INITIAL)
    if not (f in ("ü", "üe", "ue") and i not in ("n", "l", "j", "q", "x"))}
MAX_SYL = max(map(len, VALID))

ZY_INITIAL = {"zh": "ㄓ", "ch": "ㄔ", "sh": "ㄕ", "b": "ㄅ", "p": "ㄆ", "m": "ㄇ", "f": "ㄈ", "d": "ㄉ",
              "t": "ㄊ", "n": "ㄋ", "l": "ㄌ", "g": "ㄍ", "k": "ㄎ", "h": "ㄏ", "j": "ㄐ", "q": "ㄑ",
              "x": "ㄒ", "r": "ㄖ", "z": "ㄗ", "c": "ㄘ", "s": "ㄙ"}
ZY_FINAL = {"a": "ㄚ", "o": "ㄛ", "e": "ㄜ", "ê": "ㄝ", "ai": "ㄞ", "ei": "ㄟ", "ao": "ㄠ", "ou": "ㄡ",
            "an": "ㄢ", "en": "ㄣ", "ang": "ㄤ", "eng": "ㄥ", "er": "ㄦ", "i": "ㄧ", "ia": "ㄧㄚ",
            "io": "ㄧㄛ", "ie": "ㄧㄝ", "iai": "ㄧㄞ", "iao": "ㄧㄠ", "iu": "ㄧㄡ", "ian": "ㄧㄢ", "in": "ㄧㄣ",
            "iang": "ㄧㄤ", "ing": "ㄧㄥ", "u": "ㄨ", "ua": "ㄨㄚ", "uo": "ㄨㄛ", "uai": "ㄨㄞ",
            "ui": "ㄨㄟ", "uan": "ㄨㄢ", "un": "ㄨㄣ", "uang": "ㄨㄤ", "ong": "ㄨㄥ", "ü": "ㄩ",
            "üe": "ㄩㄝ", "üan": "ㄩㄢ", "ün": "ㄩㄣ", "iong": "ㄩㄥ"}
YW = {"yi": "i", "ya": "ia", "yo": "io", "yai": "iai", "ye": "ie", "yao": "iao", "you": "iu", "yan": "ian", "yin": "in",
      "yang": "iang", "ying": "ing", "yong": "iong", "yu": "ü", "yue": "üe", "yuan": "üan", "yun": "ün",
      "wu": "u", "wa": "ua", "wo": "uo", "wai": "uai", "wei": "ui", "wan": "uan", "wen": "un",
      "wang": "uang", "weng": "ong"}
ZY_TONE = {1: "", 2: "ˊ", 3: "ˇ", 4: "ˋ", 5: ""}


@dataclass(frozen=True)
class Syl:
    base: str  # lowercase, no tone mark, e.g. "lü"
    tone: int  # 1-4, 5 = neutral
    text: str  # as written, e.g. "Lǚ"

    @property
    def key(self) -> str:
        return f"{self.base}{self.tone}"


def _read_syllable(text: str) -> Syl | None:
    base, tone = [], 5
    for ch in text.lower():
        if ch in UNMARK:
            if tone != 5:
                return None  # two tone marks
            v, tone = UNMARK[ch]
            base.append(v)
        else:
            base.append(ch)
    b = "".join(base)
    return Syl(b, tone, text) if b in VALID else None


def _parses(chunk: str, first: bool = True, strict: bool = True):
    """All ways to split one apostrophe-free chunk into syllables.

    A syllable starting with a, o or e can only begin a chunk (otherwise pinyin writes an apostrophe)."""
    if not chunk:
        yield []
        return
    for n in range(min(MAX_SYL + 1, len(chunk)), 0, -1):
        s = _read_syllable(chunk[:n])
        if s and (first or not strict or s.base[0] not in "aoeê"):
            for rest in _parses(chunk[n:], False, strict):
                yield [s] + rest


def _word_parses(word: str):
    chunks = [c for c in re.split(r"['’\-]", word) if c]
    out = [[]]
    for c in chunks:
        # fall back to splits a missing apostrophe would allow (TBCL has gāoěrfū)
        ps = list(_parses(c)) or list(_parses(c, strict=False))
        out = [o + p for o in out for p in ps]
    return out


def parse(pinyin: str, count: int | None = None) -> list[list[Syl]]:
    """Split pinyin into words of syllables. With count, the parse must have exactly that many syllables."""
    pinyin = unicodedata.normalize("NFC", pinyin)
    words = [w for w in re.split(r"[\s,.!?;:]+", pinyin) if w]
    options = [_word_parses(w) for w in words]
    for w, o in zip(words, options):
        if not o:
            raise ValueError(f"not pinyin: {w!r} in {pinyin!r}")

    def search(i, remaining):
        if i == len(options):
            return [] if remaining in (None, 0) else None
        for o in options[i]:
            if remaining is not None and len(o) > remaining:
                continue
            rest = search(i + 1, None if remaining is None else remaining - len(o))
            if rest is not None:
                return [o] + rest
        return None

    result = search(0, count)
    if result is None:
        raise ValueError(f"can't split {pinyin!r} into {count} syllables")
    return result


def syllables(pinyin: str, count: int | None = None) -> list[Syl]:
    return [s for w in parse(pinyin, count) for s in w]


def zhuyin(s: Syl) -> str:
    base = YW.get(s.base, s.base)
    ini, rest = "", base
    for p in INITIALS:
        if base.startswith(p) and base != p:
            ini, rest = p, base[len(p):]
            break
    if ini in ("j", "q", "x") and rest.startswith("u"):
        rest = "ü" + rest[1:]
    if ini in ("n", "l") and rest == "ue":
        rest = "üe"
    if rest == "i" and ini in ("zh", "ch", "sh", "r", "z", "c", "s"):
        fin = ""
    else:
        fin = ZY_FINAL[rest]
    z = ZY_INITIAL.get(ini, "") + fin
    return "˙" + z if s.tone == 5 else z + ZY_TONE[s.tone]


def to_zhuyin(pinyin: str, count: int | None = None) -> str:
    """'bàba / bà' -> 'ㄅㄚˋ ˙ㄅㄚ / ㄅㄚˋ'. Alternative readings are separated by ' / '."""
    return " / ".join(" ".join(zhuyin(s) for s in syllables(alt, count)) for alt in pinyin.split(" / "))


def is_han(ch: str) -> bool:
    return "㐀" <= ch <= "鿿" or "豈" <= ch <= "﫿" or "\U00020000" <= ch <= "\U0003ffff"


def han_count(text: str) -> int:
    return sum(map(is_han, text))


def mark(base: str, tone: int) -> str:
    """('hao', 3) -> 'hǎo'."""
    if tone == 5:
        return base
    for v in ("a", "e"):
        if v in base:
            return base.replace(v, MARKS[v][tone - 1], 1)
    if "ou" in base:
        return base.replace("o", MARKS["o"][tone - 1], 1)
    i = max(base.rfind(v) for v in "iouü")
    return base[:i] + MARKS[base[i]][tone - 1] + base[i + 1:]


def word_text(keys) -> str:
    """('nü3', 'er2') -> "nǚ'ér": tone-marked syllables of one word, with apostrophes where needed."""
    out = []
    for i, k in enumerate(keys):
        s = mark(k[:-1], int(k[-1]))
        if i and k[0] in "aoeê":
            s = "'" + s
        out.append(s)
    return "".join(out)
