"""Deck content: one YAML file per level (ADR 0007). Schema: data/README.md."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import readings
from .tbcl import LEVELS, rank

DATA = Path(__file__).resolve().parent.parent / "data"
AUDIO = Path(__file__).resolve().parent.parent / "audio"
KINDS = ("tbcl", "early", "supplement")
STATUSES = ("drafted", "spot-checked", "reviewed")
VOICES = ("Neil Chuang", "Chen Mandarin Chinese")   # ADR 0009
SYNTHETIC = "(synthetic)"


def level_file(level: str) -> Path:
    return DATA / f"level-{level.replace('*', '-star')}.yaml"


@dataclass
class Form:
    zh: str
    pinyin: str
    spoken: str = ""


@dataclass
class Clip:
    file: str = ""     # path under audio/
    source: str = ""   # e.g. "TTS: <service> <voice>" or "Recording: <name or anonymous>"


@dataclass
class Entry:
    id: str
    kind: str
    level: str                       # deck level: the file it lives in
    forms: list[Form]
    meaning: str
    sentence_zh: str
    sentence_pinyin: str
    sentence_en: str
    status: str
    changed: dt.date
    tbcl_no: int | None = None
    tbcl_level: str | None = None
    sense: str = ""
    spellings: list[str] = field(default_factory=list)
    target: str = ""                 # word to mark in the sentence, if not a form of the headword
    gloss: list[str] = field(default_factory=list)  # above-level words in the sentence, explained in the note
    dialogue: bool = False           # two speakers: a line, then a reply (ADR 0010)
    note: str = ""
    word_audio: Clip = field(default_factory=Clip)
    sentence_audio: Clip = field(default_factory=Clip)
    review: str = ""                 # "full": the reviewer checks this one by one
    spoken_rank: int | None = None   # supplement: rank in NAER's spoken frequency list
    file: str = ""

    @property
    def headword(self) -> str:
        return self.forms[0].zh


class DataError(Exception):
    pass


def _clip(d) -> Clip:
    d = d or {}
    return Clip(str(d.get("file") or ""), str(d.get("source") or ""))


def parse_entry(d: dict, level: str, file: str) -> Entry:
    where = f"{file}: {d.get('id', '?')}"
    try:
        s = d.get("sentence") or {}
        tb = d.get("tbcl") or {}
        e = Entry(
            id=str(d["id"]), kind=d["kind"], level=level,
            forms=[Form(str(f["zh"]), str(f["pinyin"]), str(f.get("spoken") or "")) for f in d["forms"]],
            meaning=str(d.get("meaning") or ""),
            sentence_zh=str(s.get("zh") or ""), sentence_pinyin=str(s.get("pinyin") or ""),
            sentence_en=str(s.get("en") or ""),
            status=d["status"], changed=d["changed"],
            tbcl_no=tb.get("number"), tbcl_level=str(tb["level"]) if tb.get("level") is not None else None,
            sense=str(d.get("sense") or ""), spellings=[str(x) for x in d.get("spellings") or []],
            target=str(s.get("target") or ""), gloss=[str(x) for x in s.get("gloss") or []],
            dialogue=bool(s.get("dialogue")),
            note=str(d.get("note") or ""),
            word_audio=_clip((d.get("audio") or {}).get("word")),
            sentence_audio=_clip((d.get("audio") or {}).get("sentence")),
            review=str(d.get("review") or ""), spoken_rank=d.get("spoken_rank"), file=file,
        )
    except (KeyError, TypeError) as ex:
        raise DataError(f"{where}: missing or malformed {ex}") from ex
    return e


def validate(e: Entry, draft_ok: bool = False) -> list[str]:
    """Problems with one entry. draft_ok allows empty meaning/sentence (skeletons)."""
    p = []
    if e.kind not in KINDS:
        p.append(f"kind must be one of {KINDS}")
    if e.kind == "supplement":
        if not re.fullmatch(r"s\d{3,}", e.id):
            p.append("supplement ids look like s001")
        if e.tbcl_no is not None:
            p.append("a supplement entry has no tbcl number (it isn't in TBCL)")
    else:
        if not re.fullmatch(r"t\d{4,}", e.id):
            p.append("TBCL ids look like t0001")
        if e.tbcl_no is None or e.tbcl_level not in LEVELS:
            p.append("tbcl: {number, level} is required")
        elif (e.kind == "early") != (rank(e.tbcl_level) > rank(e.level)):
            p.append(f"kind {e.kind!r} but TBCL level {e.tbcl_level} sits in level {e.level}")
    if e.status not in STATUSES:
        p.append(f"status must be one of {STATUSES}")
    if not isinstance(e.changed, dt.date):
        p.append("changed must be a date like 2026-12-14")
    for f in e.forms:
        n = readings.han_count(f.zh)
        for r in [f.pinyin, f.spoken]:
            for alt in r.split(" / ") if r else []:
                try:
                    readings.syllables(alt, n)
                except ValueError as ex:
                    p.append(f"form {f.zh}: {ex}")
    if not draft_ok or e.sentence_zh:
        if not e.meaning:
            p.append("meaning is empty")
        if not (e.sentence_zh and e.sentence_pinyin and e.sentence_en):
            p.append("sentence needs zh, pinyin and en")
        else:
            try:
                readings.parse(e.sentence_pinyin, readings.han_count(e.sentence_zh))
            except ValueError as ex:
                p.append(f"sentence pinyin: {ex}")
            if "**" not in e.sentence_en:
                p.append("sentence en should mark the word with **…**")
            if not target_span(e):
                p.append("sentence doesn't contain the word; set sentence.target")
            if e.dialogue and (reply_start(e) is None or e.sentence_en.count(REPLY_EN) != 1):
                p.append(f"dialogue needs two turns: zh split after 。！？, en split by {REPLY_EN!r}")
    for kind, clip in (("word", e.word_audio), ("sentence", e.sentence_audio)):
        if clip.file and not (AUDIO / clip.file).is_file():
            p.append(f"audio file missing: audio/{clip.file}")
        if clip.file and not clip.source:
            p.append(f"audio {clip.file} has no source")
        p += [f"{kind} audio source: {x}" for x in source_problems(clip.source, kind == "sentence" and e.dialogue)]
    return p


def source_problems(source: str, dialogue: bool = False) -> list[str]:
    """A TTS source names its voice (both, for a dialogue) and says it is synthetic (ADR 0009, 0010)."""
    if not source.startswith("TTS"):
        return []
    p = []
    named = [v for v in VOICES if v in source]
    if dialogue and len(named) < len(VOICES):
        p.append(f"a dialogue names both voices: {', '.join(VOICES)}")
    elif not named:
        p.append(f"TTS source names no voice ({', '.join(VOICES)})")
    if SYNTHETIC not in source:
        p.append(f"TTS source should say {SYNTHETIC!r}")
    return p


def target_span(e: Entry) -> tuple[int, int] | None:
    """Where the note's word sits in its sentence."""
    cands = [e.target] if e.target else sorted({f.zh for f in e.forms} | set(e.spellings), key=len, reverse=True)
    for c in cands:
        i = e.sentence_zh.find(c)
        if c and i >= 0:
            return i, i + len(c)
    return None


REPLY_EN = " — "   # separates the two turns of a dialogue in sentence.en


def reply_start(e: Entry) -> int | None:
    """Index in sentence_zh where a dialogue's reply begins: after the first 。！？ that has text after it."""
    if not e.dialogue:
        return None
    m = re.search(r"[。！？]+(?=.)", e.sentence_zh)
    return m.end() if m else None


def turns(e: Entry) -> list[tuple[str, str]]:
    """The sentence as spoken turns: (text, voice), voice "note" or "other" (ADR 0010).

    One turn for a plain sentence. In a dialogue, the turn holding the note's word gets the note's voice."""
    r = reply_start(e)
    if r is None:
        return [(e.sentence_zh, "note")]
    span = target_span(e)
    in_reply = bool(span) and span[0] >= r
    return [(e.sentence_zh[:r], "other" if in_reply else "note"),
            (e.sentence_zh[r:], "note" if in_reply else "other")]


def load(data_dir: Path = DATA) -> list[Entry]:
    out, seen = [], {}
    for level in LEVELS:
        path = data_dir / level_file(level).name
        if not path.exists():
            continue
        items = yaml.safe_load(path.read_text(encoding="utf-8")) or []
        for d in items:
            e = parse_entry(d, level, path.name)
            if e.id in seen:
                raise DataError(f"{path.name}: duplicate id {e.id} (also in {seen[e.id]})")
            seen[e.id] = path.name
            out.append(e)
    return out


# ---------- writing ----------

def _s(v) -> str:
    """A YAML scalar, quoted only when needed (flow-safe)."""
    if isinstance(v, (dt.date, int)) and not isinstance(v, bool):
        return str(v)
    out = yaml.safe_dump([v], default_flow_style=True, allow_unicode=True, width=10**9).strip()
    return out[1:-1]


def dump(entries: list[Entry], header: str) -> str:
    lines = [f"# {header}", "# Schema: data/README.md", ""]
    for e in entries:
        lines.append(f"- id: {e.id}")
        lines.append(f"  kind: {e.kind}")
        if e.tbcl_no is not None:
            lines.append(f"  tbcl: {{number: {e.tbcl_no}, level: {_s(e.tbcl_level)}}}")
        if e.spoken_rank is not None:
            lines.append(f"  spoken_rank: {e.spoken_rank}")
        if e.sense:
            lines.append(f"  sense: {_s(e.sense)}")
        lines.append("  forms:")
        for f in e.forms:
            extra = f", spoken: {_s(f.spoken)}" if f.spoken else ""
            lines.append(f"  - {{zh: {_s(f.zh)}, pinyin: {_s(f.pinyin)}{extra}}}")
        if e.spellings:
            lines.append(f"  spellings: [{', '.join(_s(x) for x in e.spellings)}]")
        lines.append(f"  meaning: {_s(e.meaning)}")
        lines.append("  sentence:")
        lines.append(f"    zh: {_s(e.sentence_zh)}")
        lines.append(f"    pinyin: {_s(e.sentence_pinyin)}")
        lines.append(f"    en: {_s(e.sentence_en)}")
        if e.target:
            lines.append(f"    target: {_s(e.target)}")
        if e.gloss:
            lines.append(f"    gloss: [{', '.join(_s(x) for x in e.gloss)}]")
        if e.dialogue:
            lines.append("    dialogue: true")
        if e.note:
            lines.append(f"  note: {_s(e.note)}")
        lines.append("  audio:")
        for name, c in (("word", e.word_audio), ("sentence", e.sentence_audio)):
            lines.append(f"    {name}: {{file: {_s(c.file)}, source: {_s(c.source)}}}")
        if e.review:
            lines.append(f"  review: {e.review}")
        lines.append(f"  status: {e.status}")
        lines.append(f"  changed: {e.changed.isoformat()}")
        lines.append("")
    return "\n".join(lines)
