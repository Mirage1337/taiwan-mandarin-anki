"""Generate word and sentence audio with ElevenLabs (ADR 0009, 0010, 0011).

    bws-secrets.sh run -- .venv/bin/python -I tools/audio.py [options]

The API key comes from the environment (ELEVENLABS_API_KEY, injected by `bws run`).
Clips go to audio/<id>-word.mp3 and audio/<id>-sentence.mp3; data/*.yaml gets audio.{word,sentence}.
Each clip is two readings, one per voice (ADR 0011). Readings are kept in audio-parts/<id>-<kind>-<r>.mp3
(a dialogue's turns in audio-parts/<id>-<kind>-<r>-<t>.mp3), so a stopped run can resume.

    --limit N            only the first N notes (file order, Level 1 then 1*)
    --dialogues          only notes with a dialogue sentence
    --id t0072           only this note
    --redo word|sentence regenerate that clip (with --id)
    --compare            dialogues also get a Text to Dialogue version in audio-compare/
    --dry-run            list what would be generated and the characters, no API calls
    --record             no API: for clips made in the ElevenLabs web app, join the parts
                         in audio-parts/ and write the YAML
                         (--dry-run lists the files to make, with voice and text)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deck import entries  # noqa: E402

API = "https://api.elevenlabs.io"
MODEL = "eleven_v4"
FORMAT = "mp3_44100_128"
VOICE_IDS = {"Neil Chuang": "auoHciLZJwKTwYUoRTYz", "Chen Mandarin Chinese": "4NQthjVhIGGVfL3Si000"}
PAUSE = 0.4           # seconds between the two turns of a dialogue (ADR 0010)
READING_PAUSE = 0.8   # seconds between the two readings (ADR 0011)
COMPARE = ROOT / "audio-compare"
PARTS = ROOT / "audio-parts"   # readings and dialogue turns, kept so runs can resume


def voices(e: entries.Entry) -> dict[str, str]:
    """The note's voice and the other one, alternating by the number in the note ID."""
    n = int("".join(c for c in e.id if c.isdigit()))
    a, b = entries.VOICES if n % 2 == 0 else entries.VOICES[::-1]
    return {"note": a, "other": b}


def source(names: list[str]) -> str:
    return f"TTS: ElevenLabs, {' and '.join(dict.fromkeys(names))} {entries.SYNTHETIC}"


class Client:
    def __init__(self, key: str):
        self.key = key
        self.characters = 0   # from x-character-count response headers

    def _call(self, method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(API + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"xi-api-key": self.key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                self.characters += int(r.headers.get("x-character-count") or 0)
                data = r.read()
                return json.loads(data) if "json" in r.headers.get("Content-Type", "") else data
        except urllib.error.HTTPError as ex:
            detail = ex.read().decode(errors="replace")[:500]
            raise SystemExit(f"{method} {path}: HTTP {ex.code} {detail}") from None

    def subscription(self) -> dict:
        return self._call("GET", "/v1/user/subscription")

    def ensure_voice(self, name: str, voice_id: str) -> None:
        """Library voices must be in the account's voices before the API will use them."""
        req = urllib.request.Request(f"{API}/v1/voices/{voice_id}", headers={"xi-api-key": self.key})
        try:
            urllib.request.urlopen(req, timeout=30).close()
            return
        except urllib.error.HTTPError as ex:
            if ex.code not in (400, 404):
                raise SystemExit(f"voice {name}: HTTP {ex.code}") from None
        found = self._call("GET", f"/v1/shared-voices?search={urllib.request.quote(name)}&page_size=100")
        owner = next((v["public_owner_id"] for v in found.get("voices", []) if v["voice_id"] == voice_id), None)
        if not owner:
            raise SystemExit(f"voice {name} ({voice_id}) not found in the Voice Library")
        self._call("POST", f"/v1/voices/add/{owner}/{voice_id}", {"new_name": name})
        print(f"added library voice {name}")

    def speech(self, text: str, voice: str) -> bytes:
        return self._call("POST", f"/v1/text-to-speech/{VOICE_IDS[voice]}?output_format={FORMAT}",
                          {"text": text, "model_id": MODEL, "language_code": "zh"})

    def dialogue(self, inputs: list[tuple[str, str]]) -> bytes:
        return self._call("POST", f"/v1/text-to-dialogue?output_format={FORMAT}",
                          {"inputs": [{"text": t, "voice_id": VOICE_IDS[v]} for t, v in inputs],
                           "model_id": MODEL, "language_code": "zh"})


def join(clips: list[bytes], out: Path, pause: float = PAUSE) -> None:
    """Concatenate mp3 clips with a pause between them."""
    with tempfile.TemporaryDirectory() as tmp:
        args = []
        for i, c in enumerate(clips):
            p = Path(tmp) / f"{i}.mp3"
            p.write_bytes(c)
            args += ["-i", str(p)]
        n = len(clips)
        chains = [f"[{i}:a]aformat=sample_rates=44100:channel_layouts=mono[a{i}]" for i in range(n)]
        pad = "".join(f"[a{i}]apad=pad_dur={pause}[p{i}];" if i < n - 1 else "" for i in range(n))
        parts = "".join(f"[p{i}]" if i < n - 1 else f"[a{i}]" for i in range(n))
        graph = ";".join(chains) + ";" + pad + f"{parts}concat=n={n}:v=0:a=1[out]"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, "-filter_complex", graph,
                        "-map", "[out]", "-ac", "1", "-ar", "44100", "-b:a", "128k", str(out)], check=True)


Reading = list[tuple[str, str]]   # [(text, voice name)]: one item, or one per dialogue turn


def plan(e: entries.Entry) -> dict[str, list[Reading]]:
    """Clip kind -> its two readings: the note's voice first, then the voices swapped (ADR 0011)."""
    v = voices(e)
    swap = {"note": "other", "other": "note"}
    return {"word": [[(e.headword, v["note"])], [(e.headword, v["other"])]],
            "sentence": [[(t, v[who]) for t, who in entries.turns(e)],
                         [(t, v[swap[who]]) for t, who in entries.turns(e)]]}


def reading_path(e: entries.Entry, kind: str, r: int) -> Path:
    return PARTS / f"{e.id}-{kind}-{r}.mp3"


def turn_path(e: entries.Entry, kind: str, r: int, t: int) -> Path:
    return PARTS / f"{e.id}-{kind}-{r}-{t}.mp3"


def todo_parts(e: entries.Entry, kind: str, fresh: bool = False) -> list[tuple[Path, str, str]]:
    """The files still to make for a clip, or all of them if fresh: (path, voice, text)."""
    if not fresh and (entries.AUDIO / f"{e.id}-{kind}.mp3").exists():
        return []
    out = []
    for r, reading in enumerate(plan(e)[kind], 1):
        if not fresh and reading_path(e, kind, r).exists():
            continue
        if len(reading) == 1:
            out.append((reading_path(e, kind, r), reading[0][1], reading[0][0]))
        else:
            out += [(turn_path(e, kind, r, t), v, text) for t, (text, v) in enumerate(reading, 1)
                    if fresh or not turn_path(e, kind, r, t).exists()]
    return out


def assemble(e: entries.Entry, kind: str) -> bool:
    """Join turns into readings and readings into the clip, as far as the parts allow. True if the clip exists."""
    path = entries.AUDIO / f"{e.id}-{kind}.mp3"
    if path.exists():
        return True
    readings = plan(e)[kind]
    for r, reading in enumerate(readings, 1):
        turns = [turn_path(e, kind, r, t) for t in range(1, len(reading) + 1)]
        if not reading_path(e, kind, r).exists() and len(reading) > 1 and all(t.exists() for t in turns):
            join([t.read_bytes() for t in turns], reading_path(e, kind, r))
    parts = [reading_path(e, kind, r) for r in range(1, len(readings) + 1)]
    if not all(p.exists() for p in parts):
        return False
    entries.AUDIO.mkdir(exist_ok=True)
    join([p.read_bytes() for p in parts], path, READING_PAUSE)
    print(f"joined audio/{path.name}")
    return True


def save(all_entries: list[entries.Entry], level: str) -> None:
    path = entries.level_file(level)
    header = path.read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
    path.write_text(entries.dump([e for e in all_entries if e.level == level], header), encoding="utf-8")


def update_yaml(every: list[entries.Entry], e: entries.Entry, force: str | None = None) -> None:
    """Point the note's YAML at the clips in audio/."""
    changed = False
    for kind, readings in plan(e).items():
        name = f"{e.id}-{kind}.mp3"
        if not (entries.AUDIO / name).exists():
            continue
        clip = entries.Clip(name, source([v for reading in readings for _, v in reading]))
        if clip != getattr(e, f"{kind}_audio") or force == kind:
            setattr(e, f"{kind}_audio", clip)
            changed = True
    if changed:
        e.changed = dt.date.today()
        save(every, e.level)
        print(f"recorded {e.id}")


def record(every: list[entries.Entry], todo: list[entries.Entry]) -> None:
    """No API: join the parts made in the web app, then write YAML for every clip present."""
    missing = []
    for e in todo:
        for kind in plan(e):
            if not assemble(e, kind):
                missing += [p.name for p, _, _ in todo_parts(e, kind)]
        update_yaml(every, e)
    if missing:
        print(f"still missing: {', '.join(missing)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--dialogues", action="store_true")
    ap.add_argument("--id")
    ap.add_argument("--redo", choices=("word", "sentence"))
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    if a.redo and not a.id:
        ap.error("--redo needs --id")

    every = entries.load()
    todo = [e for e in every if (not a.id or e.id == a.id) and (not a.dialogues or e.dialogue)]
    if a.id and not todo:
        ap.error(f"no note {a.id}")
    if a.limit is not None:
        todo = todo[:a.limit]

    work = [(e, kind, p) for e in todo for kind in plan(e) for p in todo_parts(e, kind, kind == a.redo)]
    compare = [e for e in todo if a.compare and e.dialogue and not (COMPARE / f"{e.id}-sentence.mp3").exists()]
    chars = sum(len(t) for _, _, (_, _, t) in work) + sum(len(e.sentence_zh) for e in compare)
    print(f"{len(work)} parts to generate, {len(compare)} Text to Dialogue versions, {chars} characters")

    if a.dry_run:
        for _, _, (path, v, t) in work:
            print(f"  {path.relative_to(ROOT)}\t{v}\t{t}")
        return
    if a.record:
        record(every, todo)
        return

    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is not set: run under bws-secrets.sh run --")
    api = Client(key)
    sub = api.subscription()
    before = sub.get("character_count")
    for name, vid in VOICE_IDS.items():
        api.ensure_voice(name, vid)

    PARTS.mkdir(exist_ok=True)
    for e in todo:
        if a.redo:
            (entries.AUDIO / f"{e.id}-{a.redo}.mp3").unlink(missing_ok=True)
            for p in PARTS.glob(f"{e.id}-{a.redo}-*.mp3"):
                p.unlink()
        for kind in plan(e):
            for path, v, t in todo_parts(e, kind):
                path.write_bytes(api.speech(t, v))
                print(path.relative_to(ROOT))
            assemble(e, kind)
        update_yaml(every, e, a.redo)
        if any(c.id == e.id for c in compare):
            COMPARE.mkdir(exist_ok=True)
            out = COMPARE / f"{e.id}-sentence.mp3"
            out.write_bytes(api.dialogue(plan(e)["sentence"][0]))
            print(f"audio-compare/{out.name}")

    after = api.subscription().get("character_count")
    print(f"credits used: {after - before} (account), {api.characters} (response headers); "
          f"now {after} of {sub.get('character_limit')}")


if __name__ == "__main__":
    main()
