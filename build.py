"""Build the deck (.apkg) from data/*.yaml with the official anki package.

    python -I build.py [--version 1.0.0] [--out out] [--keep-going] [--require-audio] [--only-audio]

Never point this at a real Anki profile: it writes a throwaway collection in --out.
"""
import argparse
import datetime as dt
import hashlib
import html
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from deck import entries, lexicon, notetype, readings, tbcl  # noqa: E402

ROOT_DECK = "Taiwan Mandarin"
READING_DECK = "Taiwan Mandarin – Reading (optional)"
# Subdeck names are permanent (ADR 0005). The prefix keeps Anki's plain-text sort in level order.
SUBDECKS = {
    "1": "1 · Level 1 (TOCFL Novice 1, pre-A1)",
    "1*": "1* · Level 1* (TOCFL Novice 2, pre-A1)",
    "2": "2 · Level 2 (TOCFL Level 1, A1)",
    "2*": "2* · Level 2* (TOCFL Level 1, A1)",
    "3": "3 · Level 3 (TOCFL Level 2, A2)",
    "3*": "3* · Level 3* (TOCFL Level 2, A2)",
    "4": "4 · Level 4 (TOCFL Level 3, B1)",
    "4*": "4* · Level 4* (TOCFL Level 3, B1)",
    "5": "5 · Level 5 (TOCFL Level 4, B2)",
    "6": "6 · Level 6 (TOCFL Level 5, C1)",
    "7": "7 · Level 7 (TOCFL Level 6, C2)",
}
GUID_PREFIX = "twm-"
ROOT_DESCRIPTION = (
    "Taiwan Mandarin (華語) for speaking and listening. Unofficial. "
    "Vocabulary: TBCL 2026 word list by NAER (CC BY 4.0); TOCFL labels are approximate. "
    "Meanings and sentences are AI-drafted and checked by a native speaker; each card shows its review status. "
    "Content CC BY-SA 4.0. Corrections: https://github.com/Mirage1337/taiwan-mandarin-anki/issues"
)
READING_DESCRIPTION = (
    "Optional Reading cards (characters → meaning and sound). Study this deck only if you want them; "
    "its unstudied count is expected."
)
PRESET_NAME = "Taiwan Mandarin"
# Opt-in: Anki imports presets only if the user ticks "Import any deck presets".
PRESET = {
    "new": {"perDay": 20, "bury": True},   # 20 new cards = 10 new words a day: buried siblings fill the next day
    "rev": {"bury": True},
    "buryInterdayLearning": True,
    "newGatherPriority": 0,                 # deck order (= our frequency order)
    "newSortOrder": 1,                      # order gathered: keeps each note's cards together
}
PUNCT = {"，": ",", "。": ".", "！": "!", "？": "?", "、": ",", "：": ":", "；": ";", "…": "…",
         "「": "“", "」": "”", "『": "“", "』": "”", "—": "—", "～": "~"}


def epoch(d) -> int:
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())


def rich(text: str) -> str:
    """Escape, then **bold**."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text, quote=False))


REPLY = '<br><span class="reply">—</span> '   # starts a dialogue's second turn (ADR 0010)


def annotate(text: str, syls: list, span=None, brk=None) -> str:
    """Characters with zhuyin beside each (prototype v2 markup). brk: index where a reply starts."""
    out, k = [], 0
    for i, ch in enumerate(text):
        if i == brk:
            out.append(REPLY)
        if readings.is_han(ch):
            cls = " t" if span and span[0] <= i < span[1] else ""
            out.append(f'<span class="zc{cls}"><span class="h">{ch}</span>'
                       f'<span class="zy">{readings.zhuyin(syls[k])}</span></span>')
            k += 1
        else:
            out.append(f'<span class="pn">{html.escape(ch)}</span>')
    return "".join(out)


def mark_target(text: str, span, brk=None) -> str:
    out = []
    for i, ch in enumerate(text):
        if i == brk:
            out.append(REPLY)
        if span and i == span[0]:
            out.append('<span class="t">')
        out.append(html.escape(ch))
        if span and i == span[1] - 1:
            out.append("</span>")
    return "".join(out)


def sentence_pinyin(zh: str, pinyin: str, span, brk=None) -> str:
    """Pinyin words with the sentence's punctuation, first letter capitalized, target word in bold."""
    words = readings.parse(pinyin, readings.han_count(zh))
    tokens = [t for t in re.split(r"[\s,.!?;:]+", pinyin) if t]
    out, wi, left, start = [], -1, 0, 0
    for i, ch in enumerate(zh):
        if readings.is_han(ch):
            if left == 0:
                wi += 1
                left, start = len(words[wi]), i
                out.append([tokens[wi], start, start + left])
            left -= 1
        elif ch in PUNCT and out:
            out[-1][0] += PUNCT[ch]
    cap = lambda s: re.sub(r"^(<b>)?([a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü])",
                           lambda m: (m.group(1) or "") + m.group(2).upper(), s)
    turns = [[]]
    for text, a, b in out:
        if span and a < span[1] and span[0] < b:
            text = f"<b>{text}</b>"
        if a == brk:
            turns.append([])
        turns[-1].append(text)
    return REPLY.join(cap(" ".join(t)) for t in turns)


def variants_html(e: entries.Entry) -> str:
    bits = [f'{html.escape(f.zh)} <span class="vpy">{html.escape(f.pinyin)}</span>' for f in e.forms[1:]]
    bits += [html.escape(s) for s in e.spellings]
    return " · ".join(bits)


def level_label(e: entries.Entry) -> str:
    if e.kind == "supplement":
        return "Spoken Taiwan"
    if e.kind == "early":
        return f"TBCL {e.tbcl_level} · early"
    return f"TBCL {e.tbcl_level}"


def tags(e: entries.Entry) -> list[str]:
    t = [f"tw::level::{e.level.replace('*', '-star')}", f"tw::{e.kind}", f"tw::status::{e.status}"]
    if e.review:
        t.append(f"tw::review::{e.review}")
    return t


def media_name(e: entries.Entry, kind: str, clip: entries.Clip) -> str:
    data = (entries.AUDIO / clip.file).read_bytes()
    return f"twm-{e.id}-{kind}-{hashlib.sha256(data).hexdigest()[:10]}{Path(clip.file).suffix}"


def credit(e: entries.Entry) -> str:
    w, s = e.word_audio.source, e.sentence_audio.source
    if w and s and w != s:
        return f"Word audio: {html.escape(w)} · Sentence audio: {html.escape(s)}"
    return f"Audio: {html.escape(w or s)}" if (w or s) else ""


def fields(e: entries.Entry, media: dict) -> dict:
    head = e.forms[0]
    n = readings.han_count(head.zh)
    first = head.pinyin.split(" / ")[0]
    span = entries.target_span(e)
    brk = entries.reply_start(e)
    syls = readings.syllables(e.sentence_pinyin, readings.han_count(e.sentence_zh))
    return {
        "ID": e.id,
        "Headword": html.escape(head.zh),
        "Sense": e.sense,
        "Variants": variants_html(e),
        "Pinyin": html.escape(head.pinyin),
        "Zhuyin": readings.to_zhuyin(head.pinyin, n),
        "SpokenPinyin": html.escape(head.spoken),
        "SpokenZhuyin": readings.to_zhuyin(head.spoken, n) if head.spoken else "",
        "HeadwordHTML": annotate(head.zh, readings.syllables(first, n)),
        "Meaning": rich(e.meaning),
        "Sentence": mark_target(e.sentence_zh, span, brk),
        "SentenceHTML": annotate(e.sentence_zh, syls, span, brk),
        "SentencePinyin": sentence_pinyin(e.sentence_zh, e.sentence_pinyin, span, brk),
        "SentenceMeaning": rich(e.sentence_en).replace(entries.REPLY_EN, REPLY) if e.dialogue else rich(e.sentence_en),
        "Note": rich(e.note),
        "WordAudio": f"[sound:{media['word']}]" if "word" in media else "",
        # <audio>, not [sound:]: Anki autoplays every [sound:], and only the word should play by itself.
        "SentenceAudio": f'<audio preload="none" src="{media["sentence"]}"></audio>' if "sentence" in media else "",
        "AudioCredit": credit(e),
        "Level": level_label(e),
        "Status": e.status,
        "Extra": "",
    }


def check(es, verbose=False) -> int:
    """Validate every entry and run the sentence-level check. Returns the number of problems."""
    lx = lexicon.Lexicon.build(es)
    bad = 0
    for e in es:
        probs = entries.validate(e)
        notes = []
        if not probs:
            p, notes = lexicon.check_sentence(e, lx)
            probs += p
        for p in probs:
            print(f"{e.file} {e.id} {e.headword}: {p}")
        if verbose:
            for n in notes:
                print(f"  note {e.id} {e.headword}: {n}")
        bad += len(probs)
    return bad


def missing_audio(es) -> list[str]:
    """Entries without a word or sentence clip, one line each. Release builds require none (--require-audio)."""
    out = []
    for e in es:
        gone = [k for k, c in (("word", e.word_audio), ("sentence", e.sentence_audio)) if not c.file]
        if gone:
            out.append(f"{e.file} {e.id} {e.headword}: no {' or '.join(gone)} audio")
    return out


def only_audio(es) -> list:
    """Entries with both a word and a sentence clip (audio test builds)."""
    return [e for e in es if e.word_audio.file and e.sentence_audio.file]


def make_notetype(col):
    mm = col.models
    m = mm.new(notetype.NAME)
    for i, name in enumerate(notetype.FIELDS):
        f = mm.new_field(name)
        f["id"] = notetype.field_id(i)
        mm.add_field(m, f)
    for i, (name, q, a) in enumerate(notetype.CARD_TYPES):
        t = mm.new_template(name)
        t["qfmt"], t["afmt"], t["id"] = q, a, notetype.template_id(i)
        mm.add_template(m, t)
    m["css"] = notetype.CSS
    m["sortf"] = 0
    tmp = mm.add_dict(m).id
    # Anki assigns a fresh id on add; pin ours and the template-change date (ADR 0007).
    mt = epoch(notetype.CHANGED)
    col.db.execute("update notetypes set id=?, mtime_secs=? where id=?", notetype.ID, mt, tmp)
    col.db.execute("update fields set ntid=? where ntid=?", notetype.ID, tmp)
    col.db.execute("update templates set ntid=?, mtime_secs=? where ntid=?", notetype.ID, mt, tmp)
    col.models._clear_cache() if hasattr(col.models, "_clear_cache") else None
    return mm.get(notetype.ID)


def apply_preset(col, deck_ids):
    conf = col.decks.get_config(col.decks.add_config_returning_id(PRESET_NAME))
    for k, v in PRESET.items():
        if isinstance(v, dict):
            conf[k].update(v)
        else:
            conf[k] = v
    col.decks.save(conf)
    for did in deck_ids:
        d = col.decks.get(did)
        d["conf"] = conf["id"]
        col.decks.save(d)


def build(es, out: Path, version: str) -> Path:
    from anki.collection import Collection, DeckIdLimit, ExportAnkiPackageOptions

    out.mkdir(parents=True, exist_ok=True)
    colpath = out / "build-wipe-me.anki2"
    for p in out.glob("build-wipe-me*"):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    col = Collection(str(colpath))
    m = make_notetype(col)

    root = col.decks.id(ROOT_DECK)
    reading = col.decks.id(READING_DECK)
    for did, desc in ((root, ROOT_DESCRIPTION), (reading, READING_DESCRIPTION)):
        d = col.decks.get(did)
        d["desc"] = desc
        col.decks.save(d)
    level_decks = {lv: col.decks.id(f"{ROOT_DECK}::{name}") for lv, name in SUBDECKS.items()
                   if any(e.level == lv for e in es)}
    apply_preset(col, [root, reading, *level_decks.values()])

    for e in es:
        media = {}
        for kind, clip in (("word", e.word_audio), ("sentence", e.sentence_audio)):
            if clip.file:
                name = media_name(e, kind, clip)
                shutil.copy(entries.AUDIO / clip.file, Path(col.media.dir()) / name)
                media[kind] = name
        note = col.new_note(m)
        for k, v in fields(e, media).items():
            note[k] = v
        note.tags = tags(e)
        note.guid = GUID_PREFIX + e.id
        col.add_note(note, level_decks[e.level])
        col.set_deck([c.id for c in note.cards() if c.ord == notetype.READING_ORD], reading)
        col.db.execute("update notes set mod=? where id=?", epoch(e.changed), note.id)

    apkg = out / f"taiwan-mandarin-{version}.apkg"
    col.export_anki_package(out_path=str(apkg), limit=DeckIdLimit(root),
                            options=ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=True,
                                                             with_media=True, legacy=False))
    write_preview(col, out / "preview.html")
    col.close()
    return apkg


def write_preview(col, path: Path):
    """Static page of every card as Anki renders it (scripts and audio inert). For checking only."""
    parts = []
    for cid in col.find_cards("", order="c.nid, c.ord"):
        c = col.get_card(cid)
        q = re.sub(r"\[anki:play:.:\d+\]", '<span class="play">▶︎</span>', c.question())
        a = re.sub(r"\[anki:play:.:\d+\]", '<span class="play">▶︎</span>', c.answer())
        a = re.sub(r"<script>.*?</script>", "", a, flags=re.S)
        q, a = (re.sub(r"<style>.*?</style>", "", x, flags=re.S) for x in (q, a))
        title = f"{c.note()['ID']} · {c.template()['name']} · {c.note()['Headword']}"
        parts.append(f'<section><h3>{html.escape(title)}</h3><div class="pair">'
                     f'<div class="card">{q}</div><div class="card">{a}</div></div></section>')
    css = notetype.CSS.replace(".card {", ".card { border:1px solid #ddd; border-radius:14px; flex:1; min-width:260px;")
    path.write_text(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Deck preview</title><style>{css}
body{{margin:0;padding:16px;font-family:system-ui;background:#f3f1ec}} h3{{font-size:13px;color:#555;margin:22px 0 6px}}
.pair{{display:flex;gap:12px;flex-wrap:wrap}} .play{{display:inline-block;border:1px solid #bbb;border-radius:50%;width:28px;height:28px;line-height:28px}}
</style>{''.join(parts)}""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="dev")
    ap.add_argument("--out", type=Path, default=ROOT / "out")
    ap.add_argument("--keep-going", action="store_true", help="build even if checks fail (test builds only)")
    ap.add_argument("--check", action="store_true", help="run the checks only")
    ap.add_argument("--require-audio", action="store_true", help="fail if any entry lacks audio (release builds)")
    ap.add_argument("--only-audio", action="store_true",
                    help="build only entries with word and sentence audio (test builds; GUIDs match the real deck)")
    ap.add_argument("--verbose", action="store_true", help="also list words accepted by splitting")
    a = ap.parse_args()

    if notetype.current_hash() != notetype.TEMPLATES_HASH:
        sys.exit(f"Note type changed. Bump notetype.CHANGED to today and set TEMPLATES_HASH = "
                 f"{notetype.current_hash()!r}.")
    es = entries.load()
    bad = check(es, a.verbose)
    if a.require_audio:
        missing = missing_audio(es)
        for m in missing:
            print(m)
        bad += len(missing)
    print(f"{len(es)} entries, {bad} problems")
    if a.check:
        sys.exit(1 if bad else 0)
    if bad and not a.keep_going:
        sys.exit("Fix the problems above, or use --keep-going for a test build.")
    if a.only_audio:   # after the checks, which need the whole word list
        es = only_audio(es)
        print(f"--only-audio: {len(es)} entries")
    print("wrote", build(es, a.out, a.version))


if __name__ == "__main__":
    main()
