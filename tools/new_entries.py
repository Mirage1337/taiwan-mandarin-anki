"""Add TBCL entries to a level file as empty skeletons (status: drafted).

    python -I tools/new_entries.py 1             # every TBCL level-1 entry not yet in the deck
    python -I tools/new_entries.py 1 --early 1652 1394   # pull TBCL 1652, 1394 forward into level 1

IDs are t + the TBCL 2026 序號 (t0004 = 序號 4). They never change afterwards (ADR 0006).
Existing entries are left untouched.
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deck import entries, tbcl  # noqa: E402


def skeleton(row: tbcl.Row, level: str, today: dt.date) -> entries.Entry:
    return entries.Entry(
        id=f"t{row.no:04d}", kind="tbcl" if row.level == level else "early", level=level,
        forms=[entries.Form(f.zh, f.pinyin, f.spoken) for f in row.forms],
        meaning="", sentence_zh="", sentence_pinyin="", sentence_en="",
        status="drafted", changed=today, tbcl_no=row.no, tbcl_level=row.level,
        sense=row.sense, spellings=row.spellings,
        review="full" if row.level != level else "",
    )


def header(level: str) -> str:
    return f"Level {level}: TBCL 2026 第{level}級 entries, plus early entries and supplement placed here."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("level", choices=tbcl.LEVELS)
    ap.add_argument("--early", type=int, nargs="*", default=None, help="TBCL 序號 to pull forward")
    a = ap.parse_args()
    rows = {r.no: r for r in tbcl.load()}
    existing = entries.load()
    have = {e.tbcl_no for e in existing if e.tbcl_no}
    path = entries.level_file(a.level)
    mine = [e for e in existing if e.level == a.level]
    if a.early is not None:
        new = [rows[n] for n in a.early]
        for r in new:
            if tbcl.rank(r.level) <= tbcl.rank(a.level):
                sys.exit(f"TBCL {r.no} is level {r.level}, not later than {a.level}")
    else:
        new = [r for r in rows.values() if r.level == a.level]
    added = [skeleton(r, a.level, dt.date.today()) for r in new if r.no not in have]
    path.write_text(entries.dump(mine + added, header(a.level)), encoding="utf-8")
    print(f"{path.name}: added {len(added)}, now {len(mine) + len(added)} entries")


if __name__ == "__main__":
    main()
