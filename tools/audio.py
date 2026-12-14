"""Generate word and sentence audio with ElevenLabs (ADR 0009, 0010).

    bws-secrets.sh run -- .venv/bin/python -I tools/audio.py [options]

The API key comes from the environment (ELEVENLABS_API_KEY, injected by `bws run`).
Clips go to audio/<id>-word.mp3 and audio/<id>-sentence.mp3; data/*.yaml gets audio.{word,sentence}.
Existing clips are kept, so a stopped run can resume.

    --limit N            only the first N notes (file order, Level 1 then 1*)
    --dialogues          only notes with a dialogue sentence
    --id t0072           only this note
    --redo word|sentence regenerate that clip (with --id)
    --compare            dialogues also get a Text to Dialogue version in audio-compare/
    --dry-run            list what would be generated and the characters, no API calls
    --record             no API: for clips made in the ElevenLabs web app, join dialogue turns
                         from audio-parts/<id>-sentence-<n>.mp3 and write the YAML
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
PAUSE = 0.4   # seconds between the two turns of a dialogue (ADR 0010)
COMPARE = ROOT / "audio-compare"
PARTS = ROOT / "audio-parts"   # dialogue turns made by hand (--record joins them)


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


def join(clips: list[bytes], out: Path) -> None:
    """Concatenate mp3 clips with a pause between them."""
    with tempfile.TemporaryDirectory() as tmp:
        args = []
        for i, c in enumerate(clips):
            p = Path(tmp) / f"{i}.mp3"
            p.write_bytes(c)
            args += ["-i", str(p)]
        n = len(clips)
        chains = [f"[{i}:a]aformat=sample_rates=44100:channel_layouts=mono[a{i}]" for i in range(n)]
        pad = "".join(f"[a{i}]apad=pad_dur={PAUSE}[p{i}];" if i < n - 1 else "" for i in range(n))
        parts = "".join(f"[p{i}]" if i < n - 1 else f"[a{i}]" for i in range(n))
        graph = ";".join(chains) + ";" + pad + f"{parts}concat=n={n}:v=0:a=1[out]"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, "-filter_complex", graph,
                        "-map", "[out]", "-ac", "1", "-ar", "44100", "-b:a", "128k", str(out)], check=True)


def plan(e: entries.Entry) -> dict[str, list[tuple[str, str]]]:
    """Clip kind -> [(text, voice name)] (one item, or one per dialogue turn)."""
    v = voices(e)
    return {"word": [(e.headword, v["note"])],
            "sentence": [(text, v[who]) for text, who in entries.turns(e)]}


def save(all_entries: list[entries.Entry], level: str) -> None:
    path = entries.level_file(level)
    header = path.read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
    path.write_text(entries.dump([e for e in all_entries if e.level == level], header), encoding="utf-8")


def record(every: list[entries.Entry], todo: list[entries.Entry]) -> None:
    """No API: join dialogue turns from audio-parts/, then write YAML for every clip present."""
    today = dt.date.today()
    missing = []
    for e in todo:
        changed = False
        for kind, parts in plan(e).items():
            name = f"{e.id}-{kind}.mp3"
            path = entries.AUDIO / name
            turns = [PARTS / f"{e.id}-{kind}-{i}.mp3" for i in range(1, len(parts) + 1)]
            if not path.exists() and len(parts) > 1 and all(t.exists() for t in turns):
                entries.AUDIO.mkdir(exist_ok=True)
                join([t.read_bytes() for t in turns], path)
                print(f"joined audio/{name}")
            if not path.exists():
                missing.append(name)
                continue
            clip = entries.Clip(name, source([v for _, v in parts]))
            if clip != getattr(e, f"{kind}_audio"):
                setattr(e, f"{kind}_audio", clip)
                changed = True
        if changed:
            e.changed = today
            save(every, e.level)
            print(f"recorded {e.id}")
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

    work = []   # (entry, kind, [(text, voice)])
    for e in todo:
        for kind, parts in plan(e).items():
            if a.redo == kind or (not a.redo and not (entries.AUDIO / f"{e.id}-{kind}.mp3").exists()):
                work.append((e, kind, parts))
    compare = [e for e in todo if a.compare and e.dialogue and not (COMPARE / f"{e.id}-sentence.mp3").exists()]
    chars = sum(len(t) for _, _, parts in work for t, _ in parts) + sum(len(e.sentence_zh) for e in compare)
    print(f"{len(work)} clips to generate, {len(compare)} Text to Dialogue versions, {chars} characters")

    if a.dry_run:
        for e, kind, parts in work:
            if len(parts) == 1:
                print(f"  audio/{e.id}-{kind}.mp3\t{parts[0][1]}\t{parts[0][0]}")
            else:
                for i, (t, v) in enumerate(parts, 1):
                    print(f"  {PARTS.name}/{e.id}-{kind}-{i}.mp3\t{v}\t{t}")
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

    entries.AUDIO.mkdir(exist_ok=True)
    today = dt.date.today()
    for e in todo:
        changed = False
        for kind, parts in plan(e).items():
            name = f"{e.id}-{kind}.mp3"
            path = entries.AUDIO / name
            if a.redo == kind or not path.exists():
                clips = [api.speech(t, v) for t, v in parts]
                if len(clips) == 1:
                    path.write_bytes(clips[0])
                else:
                    join(clips, path)
                print(f"audio/{name}")
            clip = entries.Clip(name, source([v for _, v in parts]))
            if clip != getattr(e, f"{kind}_audio") or a.redo == kind:
                setattr(e, f"{kind}_audio", clip)
                changed = True
        if changed:
            e.changed = today
            save(every, e.level)
        if any(c.id == e.id for c in compare):
            COMPARE.mkdir(exist_ok=True)
            out = COMPARE / f"{e.id}-sentence.mp3"
            out.write_bytes(api.dialogue([(t, v) for t, v in plan(e)["sentence"]]))
            print(f"audio-compare/{out.name}")

    after = api.subscription().get("character_count")
    print(f"credits used: {after - before} (account), {api.characters} (response headers); "
          f"now {after} of {sub.get('character_limit')}")


if __name__ == "__main__":
    main()
