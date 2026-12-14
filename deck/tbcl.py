"""TBCL 2026 word list: parsing rows into forms, readings and spoken forms."""
from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

LEVELS = ["1", "1*", "2", "2*", "3", "3*", "4", "4*", "5", "6", "7"]
LEXICON = Path(__file__).resolve().parent.parent / "data" / "tbcl" / "words.tsv"
APPENDIX = Path(__file__).resolve().parent.parent / "data" / "tbcl" / "appendix.tsv"
BREVE = str.maketrans("ăĕĭŏŭ", "ǎěǐǒǔ")


def rank(level: str) -> int:
    return LEVELS.index(level)


def parse_level(text: str) -> str:
    m = re.search(r"第(\d\*?)級", text)
    if not m:
        raise ValueError(f"bad level {text!r}")
    return m.group(1)


@dataclass
class Form:
    zh: str
    pinyin: str          # citation reading; alternatives separated by " / "
    spoken: str = ""     # TBCL (變) form, if any


@dataclass
class Row:
    no: int
    level: str
    word: str            # raw 詞語 cell, e.g. "爸爸／爸" or "本1"
    zhuyin: str
    pinyin: str
    variants: str
    sense: str = ""
    forms: list[Form] = field(default_factory=list)
    spellings: list[str] = field(default_factory=list)


def clean(s: str | None) -> str:
    s = unicodedata.normalize("NFC", (s or "").translate(BREVE))
    return re.sub(r"\s+", " ", s).strip()


def _split_spoken(reading: str) -> tuple[str, str]:
    if "(變)" in reading:
        a, b = reading.split("(變)")
        return a.strip(), b.strip()
    return reading.strip(), ""


def parse_row(no, word, level, zhuyin, pinyin, variants) -> Row:
    word, pinyin, zhuyin, variants = clean(word), clean(pinyin), clean(zhuyin), clean(variants)
    row = Row(int(no), parse_level(level), word, zhuyin, pinyin, variants)
    zhs = word.split("／")
    m = re.fullmatch(r"(.*?)(\d+)", zhs[0])
    if m and len(zhs) == 1:
        zhs, row.sense = [m.group(1)], m.group(2)
    readings = [r.strip() for r in pinyin.split(" / ")]
    if len(readings) == len(zhs):
        for zh, r in zip(zhs, readings):
            cit, spoken = _split_spoken(r)
            row.forms.append(Form(zh, cit, spoken))
    elif len(zhs) == 1:  # one form with alternative readings, e.g. 和 hé / hàn
        cits = [_split_spoken(r) for r in readings]
        row.forms.append(Form(zhs[0], " / ".join(c for c, _ in cits), " / ".join(s for _, s in cits if s)))
    else:
        raise ValueError(f"TBCL {no}: {len(zhs)} forms but {len(readings)} readings: {word} {pinyin}")
    row.spellings = [v for v in re.split(r"[／、]", variants) if v]
    return row


def zhuyin_by_form(row: Row) -> list[tuple[str, str]]:
    """TBCL's own zhuyin as (citation, spoken) per form, for cross-checking."""
    parts = [p.strip() for p in row.zhuyin.split(" / ")]
    if len(row.forms) == 1 and len(parts) > 1:
        cits = [_split_spoken(p) for p in parts]
        return [(" / ".join(c for c, _ in cits), " / ".join(s for _, s in cits if s))]
    return [_split_spoken(p) for p in parts]


def load(path: Path = LEXICON) -> list[Row]:
    with open(path, encoding="utf-8", newline="") as f:
        return [parse_row(r["no"], r["word"], r["level"], r["zhuyin"], r["pinyin"], r["variants"])
                for r in csv.DictReader(f, delimiter="\t")]


@dataclass
class AppendixWord:
    kind: str    # "affix" (附錄一) or "extension" (附錄二)
    level: str
    word: str
    pinyin: str
    related: list[str]


def load_appendix(path: Path = APPENDIX) -> list[AppendixWord]:
    with open(path, encoding="utf-8", newline="") as f:
        return [AppendixWord(r["kind"], parse_level(r["level"]), clean(r["word"]), clean(r["pinyin"]),
                             [w for w in clean(r["related"]).split("、") if w])
                for r in csv.DictReader(f, delimiter="\t")]
