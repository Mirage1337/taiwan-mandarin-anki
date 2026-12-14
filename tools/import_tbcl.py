"""Extract the TBCL 2026 xlsx into data/tbcl/*.tsv and check its readings.

    python -I tools/import_tbcl.py source/tbcl/<TBCL xlsx>

The TSVs keep TBCL's text as published (CC BY 4.0, NAER). The script then parses every
row and reports rows whose zhuyin doesn't match their pinyin.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import openpyxl  # noqa: E402

from deck import readings, tbcl  # noqa: E402


def norm_zy(s: str) -> str:
    return " ".join(s.replace("　", " ").split())


def extract(xlsx: Path) -> None:
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    main, app1, app2 = wb.worksheets[:3]
    tbcl.LEXICON.parent.mkdir(parents=True, exist_ok=True)
    with open(tbcl.LEXICON, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["no", "word", "level", "zhuyin", "pinyin", "variants"])
        for i, r in enumerate(main.iter_rows(values_only=True)):
            if i and r[0] is not None:
                w.writerow([r[0], r[1], r[2], r[3], r[4], r[5] or ""])
    with open(tbcl.APPENDIX, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["kind", "no", "word", "level", "pinyin", "related"])
        for i, r in enumerate(app1.iter_rows(values_only=True)):
            if i and r[0] is not None:
                w.writerow(["affix", r[0], r[1], r[2], "", r[4] or ""])
        for i, r in enumerate(app2.iter_rows(values_only=True)):
            if i and r[0] is not None:
                w.writerow(["extension", r[0], r[1], r[2], r[4], r[5] or ""])


def check() -> int:
    bad = 0
    for row in tbcl.load():
        try:
            given = tbcl.zhuyin_by_form(row)
            for form, (zy, spoken_zy) in zip(row.forms, given):
                n = readings.han_count(form.zh)
                if readings.to_zhuyin(form.pinyin, n) != norm_zy(zy):
                    raise ValueError(f"{form.pinyin} -> {readings.to_zhuyin(form.pinyin, n)}, TBCL has {zy}")
                if form.spoken and readings.to_zhuyin(form.spoken, n) != norm_zy(spoken_zy):
                    raise ValueError(f"spoken {form.spoken} -> {readings.to_zhuyin(form.spoken, n)}, TBCL has {spoken_zy}")
        except ValueError as e:
            bad += 1
            print(f"{row.no}\t{row.level}\t{row.word}\t{e}")
    return bad


if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract(Path(sys.argv[1]))
    n = check()
    print(f"{n} rows with problems", file=sys.stderr)
