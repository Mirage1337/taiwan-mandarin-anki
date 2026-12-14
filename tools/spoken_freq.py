"""NAER 通用詞頻表 (CC BY): write the spoken column as word<TAB>rank, and list supplement candidates.

    python -I tools/spoken_freq.py source/naer-frequency/<xlsx>     # writes source/naer-frequency/spoken.tsv
    python -I tools/spoken_freq.py --candidates 1500                # frequent spoken words TBCL lacks or has late
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "source" / "naer-frequency" / "spoken.tsv"


def extract(xlsx: Path):
    import openpyxl
    ws = openpyxl.load_workbook(xlsx, read_only=True).worksheets[0]
    head = next(ws.iter_rows(values_only=True))
    col = next(i for i, h in enumerate(head) if h and h.startswith("口語") and "序位" in h)
    with open(OUT, "w", encoding="utf-8") as f:
        for i, r in enumerate(ws.iter_rows(values_only=True)):
            if i and r[col]:
                f.write(f"{r[1]}\t{r[col]}\n")


def load() -> dict[str, int]:
    ranks = {}
    with open(OUT, encoding="utf-8") as f:
        for line in f:
            w, r = line.rstrip("\n").split("\t")
            ranks[w] = min(int(r), ranks.get(w, 10**9))
    return ranks


def candidates(top: int):
    from deck import tbcl
    level = {}
    for row in tbcl.load():
        for z in [f.zh for f in row.forms] + row.spellings:
            level.setdefault(z, row.level)
    for w, r in sorted(load().items(), key=lambda x: x[1]):
        if r <= top and level.get(w) not in ("1", "1*"):
            print(f"{r}\t{w}\t{level.get(w, '-')}")


if __name__ == "__main__":
    if sys.argv[1] == "--candidates":
        candidates(int(sys.argv[2]))
    else:
        extract(Path(sys.argv[1]))
