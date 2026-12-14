"""Word levels and readings, for the sentence-level check and reading suggestions.

A word's level is the lowest level at which a learner meets it in this deck: its TBCL level,
or the level an early or supplement entry places it in.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import readings, tbcl
from .entries import Entry

# Function words TBCL leaves to its grammar list, with the level we allow them from.
GRAMMAR = {"了": ("1", ["le"])}


@dataclass
class Word:
    level: int                                    # rank in tbcl.LEVELS
    readings: list[tuple[str, ...]] = field(default_factory=list)
    sources: set[str] = field(default_factory=set)
    text: str = ""                                 # pinyin as written in the source


def _keys(pinyin: str, n: int) -> list[tuple[str, ...]]:
    out = []
    for alt in pinyin.split(" / "):
        try:
            out.append(tuple(s.key for s in readings.syllables(alt, n)))
        except ValueError:
            pass
    return out


class Lexicon:
    def __init__(self):
        self.words: dict[str, list[Word]] = {}

    def add(self, zh: str, level: str, pinyin: str, source: str):
        n = readings.han_count(zh)
        if n != len(zh):
            return
        w = Word(tbcl.rank(level), _keys(pinyin, n), {source}, pinyin.split(" / ")[0])
        self.words.setdefault(zh, []).append(w)

    @classmethod
    def build(cls, deck_entries: list[Entry]) -> "Lexicon":
        lx = cls()
        for row in tbcl.load():
            for i, f in enumerate(row.forms):
                lx.add(f.zh, row.level, f.pinyin, f"TBCL {row.no}")
            for i, sp in enumerate(row.spellings):
                f = row.forms[i] if len(row.spellings) == len(row.forms) else row.forms[0]
                lx.add(sp, row.level, f.pinyin, f"TBCL {row.no}")
        for a in tbcl.load_appendix():
            if a.kind == "extension":
                for zh, py in zip(a.word.split("／"), a.pinyin.split(" / ")):
                    lx.add(zh, a.level, py, "TBCL appendix")
        for zh, (level, pys) in GRAMMAR.items():
            for py in pys:
                lx.add(zh, level, py, "grammar")
        for e in deck_entries:
            if e.kind != "tbcl":
                for f in e.forms + [type(e.forms[0])(s, e.forms[0].pinyin) for s in e.spellings]:
                    lx.add(f.zh, e.level, f.pinyin, f"{e.kind} {e.id}")
        return lx

    def level(self, zh: str, keys: tuple[str, ...] | None = None) -> tuple[int | None, bool]:
        """(lowest level, reading matched). keys=None ignores the reading."""
        ws = self.words.get(zh, [])
        if not ws:
            return None, False
        match = [w for w in ws if keys is None or keys in w.readings]
        if not match:
            return min(w.level for w in ws), False
        return min(w.level for w in match), True

    def all_readings(self, zh: str) -> list[tuple[str, ...]]:
        return sorted({r for w in self.words.get(zh, []) for r in w.readings})

    def split(self, zh: str, keys: tuple[str, ...], max_level: int) -> list[str] | None:
        """Cover zh with known words at or below max_level whose readings match, fewest pieces first."""
        best: list[list[str] | None] = [None] * (len(zh) + 1)
        best[0] = []
        for i in range(len(zh)):
            if best[i] is None:
                continue
            for j in range(i + 1, len(zh) + 1):
                lvl, ok = self.level(zh[i:j], keys[i:j])
                if lvl is not None and ok and lvl <= max_level:
                    cand = best[i] + [zh[i:j]]
                    if best[j] is None or len(cand) < len(best[j]):
                        best[j] = cand
        return best[len(zh)]


def sentence_words(e: Entry) -> list[tuple[str, tuple[str, ...], int]]:
    """The sentence as (characters, syllable keys, index of first character among Han characters) per pinyin word."""
    words = readings.parse(e.sentence_pinyin, readings.han_count(e.sentence_zh))
    han = [c for c in e.sentence_zh if readings.is_han(c)]
    out, i = [], 0
    for w in words:
        out.append(("".join(han[i:i + len(w)]), tuple(s.key for s in w), i))
        i += len(w)
    return out


def _own_positions(e: Entry) -> set[int]:
    """Han-character positions where the note's own word appears in its sentence."""
    han = "".join(c for c in e.sentence_zh if readings.is_han(c))
    own = {f.zh for f in e.forms} | set(e.spellings) | ({e.target} if e.target else set())
    pos = set()
    for w in own:
        start = han.find(w)
        while w and start >= 0:
            pos.update(range(start, start + len(w)))
            start = han.find(w, start + 1)
    return pos


def check_sentence(e: Entry, lx: Lexicon) -> tuple[list[str], list[str]]:
    """(problems, notes). Problems: words above the note's level, unknown words, readings TBCL doesn't have."""
    problems, notes = [], []
    max_level = tbcl.rank(e.level)
    own = _own_positions(e)
    for zh, keys, start in sentence_words(e):
        if zh in e.gloss or all(i in own for i in range(start, start + len(zh))):
            continue
        lvl, ok = lx.level(zh, keys)
        if lvl is not None and ok and lvl <= max_level:
            continue
        parts = lx.split(zh, keys, max_level)
        if parts and len(parts) > 1:
            if lvl is not None:
                notes.append(f"{zh} read as {'+'.join(parts)} (as one word: level {tbcl.LEVELS[lvl]})")
            continue
        if lvl is None:
            problems.append(f"{zh}: not in TBCL or the deck (gloss it, or rephrase)")
        elif not ok:
            want = " / ".join(" ".join(k) for k in lx.all_readings(zh))
            problems.append(f"{zh}: reading {' '.join(keys)} not in TBCL ({want})")
        else:
            problems.append(f"{zh}: level {tbcl.LEVELS[lvl]}, above {e.level} (gloss it, or rephrase)")
    return problems, notes
