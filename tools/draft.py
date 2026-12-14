"""Bulk drafting helpers. The YAML files stay the source of truth.

    python -I tools/draft.py suggest 我爸爸今天不在家。      # suggested Taiwan reading for a sentence
    python -I tools/draft.py merge drafts.txt               # fill entries from draft lines
    python -I tools/draft.py order                          # sort each level file by spoken frequency

Draft lines:  id | meaning | sentence | English (word in **…**) | note | options
Options (;-separated): py=<sentence pinyin>  target=<word>  gloss=<w1,w2>
  New supplement entries also take: level=1  forms=不要:bùyào:búyào,…  spellings=臺灣  rank=132
The sentence pinyin is suggested from TBCL readings unless py= is given. Check every flagged word.
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from deck import entries, lexicon, readings, tbcl  # noqa: E402


def suggest(zh: str, lx: lexicon.Lexicon, max_level: int = 99) -> tuple[str, list[str]]:
    """Segment zh into known words and read each with its lowest-level TBCL reading.

    Prefers words at or below max_level, then fewest pieces."""
    from pypinyin import Style, pinyin as pp
    han = "".join(c for c in zh if readings.is_han(c))
    # cost: fewest pieces, then fewest unknown characters, then lowest levels
    best = [None] * (len(han) + 1)
    best[0] = ((0, 0, 0, 0), [])
    for i in range(len(han)):
        if best[i] is None:
            continue
        for j in range(i + 1, min(len(han), i + 8) + 1):
            w = han[i:j]
            known = w in lx.words
            if known or j == i + 1:
                lvl = min(x.level for x in lx.words[w]) if known else 20
                c = best[i][0]
                cost = (c[0] + (lvl > max_level), c[1] + 1, c[2] + (not known), c[3] + lvl)
                if best[j] is None or cost < best[j][0]:
                    best[j] = (cost, best[i][1] + [w])
    best = [b[1] if b else None for b in best]
    words, flags = [], []
    for w in best[len(han)]:
        ws = sorted(lx.words.get(w, []), key=lambda x: x.level)
        rs = list(dict.fromkeys(r for x in ws for r in x.readings))  # TBCL's order
        rs.sort(key=lambda r: min(x.level for x in ws if r in x.readings))
        if rs:
            if len(rs) > 1:
                flags.append(f"{w}: {' | '.join(readings.word_text(r) for r in rs)}")
            texts = [x.text for x in ws if rs[0] in x.readings and x.text]
            words.append(texts[0] if texts else readings.word_text(rs[0]))
        else:
            py = pp(w, style=Style.TONE3, neutral_tone_with_five=True, heteronym=True)
            keys = tuple(o[0] for o in py)
            alts = [o for o in py if len(o) > 1]
            flags.append(f"{w}: not in TBCL, pypinyin {readings.word_text(keys)}" + (f" (or {alts})" if alts else ""))
            words.append(readings.word_text(keys))
    return " ".join(words), flags


def parse_opts(s: str) -> dict:
    out = {}
    for part in [p.strip() for p in s.split(";") if p.strip()]:
        k, _, v = part.partition("=")
        out[k.strip()] = v.strip()
    return out


def save(all_entries):
    for level in tbcl.LEVELS:
        mine = [e for e in all_entries if e.level == level]
        if mine:
            entries.level_file(level).write_text(entries.dump(mine, header(level)), encoding="utf-8")


def header(level):
    return f"Level {level}: TBCL 2026 第{level}級 entries, plus early entries and supplement placed here."


def merge(path: Path):
    es = entries.load()
    by_id = {e.id: e for e in es}
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    today = dt.date.today()
    pending = []
    for line in lines:
        parts = [p.strip() for p in line.split("|")]
        parts += [""] * (6 - len(parts))
        id_, meaning, zh, en, note, opts = parts[:6]
        o = parse_opts(opts)
        e = by_id.get(id_)
        if e is None:
            if not id_.startswith("s"):
                sys.exit(f"unknown id {id_}")
            forms = [entries.Form(*(f.split(":") + [""])[:3]) for f in o["forms"].split(",")]
            e = entries.Entry(id=id_, kind="supplement", level=o["level"], forms=forms, meaning="",
                              sentence_zh="", sentence_pinyin="", sentence_en="", status="drafted",
                              changed=today, spellings=[x for x in o.get("spellings", "").split(",") if x],
                              review="full", spoken_rank=int(o["rank"]) if o.get("rank") else None)
            es.append(e)
            by_id[id_] = e
        e.meaning, e.sentence_zh, e.sentence_en, e.note = meaning, zh, en, note
        e.target = o.get("target", "")
        e.gloss = [x for x in o.get("gloss", "").split(",") if x]
        e.changed = today
        pending.append((e, o.get("py")))
    lx = lexicon.Lexicon.build(es)
    for e, py in pending:
        if py:
            e.sentence_pinyin = py
        else:
            e.sentence_pinyin, flags = suggest(e.sentence_zh, lx, tbcl.rank(e.level))
            for f in flags:
                print(f"{e.id} {e.sentence_zh}  ? {f}")
    save(es)
    print(f"merged {len(pending)} drafts")


def order():
    import spoken_freq
    ranks = spoken_freq.load()
    es = entries.load()

    def key(e):
        r = min([ranks.get(z, 10**6) for z in [f.zh for f in e.forms] + e.spellings])
        return (r, e.tbcl_no or 0)
    for e in es:
        if e.kind != "tbcl" and e.spoken_rank is None:
            r = key(e)[0]
            e.spoken_rank = r if r < 10**6 else None
    save([e for level in tbcl.LEVELS for e in sorted((x for x in es if x.level == level), key=key)])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "suggest":
        lx = lexicon.Lexicon.build(entries.load())
        for s in sys.argv[2:]:
            py, flags = suggest(s, lx)
            print(s, "→", py)
            for f in flags:
                print("   ?", f)
    elif cmd == "merge":
        merge(Path(sys.argv[2]))
    elif cmd == "order":
        order()
