"""PROTOTYPE: builds a throwaway .apkg comparing three card layouts. Not the real build.

Question it answers: what should a card look like, how much fits, and can zhuyin be
shown/hidden per user? Three note types (A, B, C), each in its own subdeck, same 12 notes.

Run:  python -I build_prototype.py <path-to-audio-samples-dir> <out-dir>
Needs the `anki` package (26.11). Uses a throwaway collection inside <out-dir>.
"""
import html
import os
import re
import shutil
import sys

from anki.collection import Collection, DeckIdLimit, ExportAnkiPackageOptions

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from content import NOTES  # noqa: E402

# ---------- readings: tone-number syllables -> pinyin / zhuyin ----------
INITIALS = [("zh", "ㄓ"), ("ch", "ㄔ"), ("sh", "ㄕ"), ("b", "ㄅ"), ("p", "ㄆ"), ("m", "ㄇ"), ("f", "ㄈ"),
            ("d", "ㄉ"), ("t", "ㄊ"), ("n", "ㄋ"), ("l", "ㄌ"), ("g", "ㄍ"), ("k", "ㄎ"), ("h", "ㄏ"),
            ("j", "ㄐ"), ("q", "ㄑ"), ("x", "ㄒ"), ("r", "ㄖ"), ("z", "ㄗ"), ("c", "ㄘ"), ("s", "ㄙ")]
FINALS = {"a": "ㄚ", "o": "ㄛ", "e": "ㄜ", "ai": "ㄞ", "ei": "ㄟ", "ao": "ㄠ", "ou": "ㄡ", "an": "ㄢ",
          "en": "ㄣ", "ang": "ㄤ", "eng": "ㄥ", "er": "ㄦ", "i": "ㄧ", "ia": "ㄧㄚ", "ie": "ㄧㄝ",
          "iao": "ㄧㄠ", "iu": "ㄧㄡ", "ian": "ㄧㄢ", "in": "ㄧㄣ", "iang": "ㄧㄤ", "ing": "ㄧㄥ",
          "u": "ㄨ", "ua": "ㄨㄚ", "uo": "ㄨㄛ", "uai": "ㄨㄞ", "ui": "ㄨㄟ", "uan": "ㄨㄢ", "un": "ㄨㄣ",
          "uang": "ㄨㄤ", "ong": "ㄨㄥ", "ü": "ㄩ", "üe": "ㄩㄝ", "üan": "ㄩㄢ", "ün": "ㄩㄣ", "iong": "ㄩㄥ"}
YW = {"yi": "i", "ya": "ia", "ye": "ie", "yao": "iao", "you": "iu", "yan": "ian", "yin": "in",
      "yang": "iang", "ying": "ing", "yong": "iong", "yu": "ü", "yue": "üe", "yuan": "üan", "yun": "ün",
      "wu": "u", "wa": "ua", "wo": "uo", "wai": "uai", "wei": "ui", "wan": "uan", "wen": "un",
      "wang": "uang", "weng": "ong"}
TONE_ZY = {"1": "", "2": "ˊ", "3": "ˇ", "4": "ˋ", "5": ""}
MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def zhuyin(syl):
    base, tone = syl[:-1].replace("v", "ü"), syl[-1]
    base = YW.get(base, base)
    ini, rest = "", base
    for p, z in INITIALS:
        if base.startswith(p):
            ini, rest = z, base[len(p):]
            break
    if ini in "ㄐㄑㄒ" and ini and rest.startswith("u"):
        rest = "ü" + rest[1:]
    fin = "" if (rest == "i" and ini in "ㄓㄔㄕㄖㄗㄘㄙ" and ini) else FINALS[rest]
    z = ini + fin
    return ("˙" + z) if tone == "5" else z + TONE_ZY[tone]


def pinyin(syl):
    base, tone = syl[:-1].replace("v", "ü"), int(syl[-1])
    if tone == 5:
        return base
    for v in ("a", "e"):
        if v in base:
            return base.replace(v, MARKS[v][tone - 1], 1)
    if "ou" in base:
        return base.replace("o", MARKS["o"][tone - 1], 1)
    i = max(base.rfind(v) for v in "iouü")
    return base[:i] + MARKS[base[i]][tone - 1] + base[i + 1:]


def is_han(ch):
    return "一" <= ch <= "鿿"


def annotate(text, syls, target=""):
    """Return (furigana markup, side-zhuyin html, pinyin string) for text."""
    syls = syls.split()
    tpos = set()
    if target and target in text:
        s = text.index(target)
        tpos = set(range(s, s + len(target)))
    furi, side, py, k = [], [], [], 0
    for i, ch in enumerate(text):
        if is_han(ch):
            syl = syls[k]
            k += 1
            zy = zhuyin(syl)
            cls = " t" if i in tpos else ""
            furi.append(f' <span class="r{cls}">{ch}[{zy}]</span>' if False else f" {ch}[{zy}]")
            side.append(f'<span class="zc{cls}"><span class="h">{ch}</span><span class="zy">{zy}</span></span>')
            py.append(pinyin(syl))
        else:
            furi.append(ch)
            side.append(f'<span class="pn">{html.escape(ch)}</span>')
            py.append(ch)
    assert k == len(syls), (text, syls)
    # join pinyin: syllables of a target word together, others spaced (rough, prototype only)
    pys = " ".join(py)
    pys = re.sub(r" ([，。！？、])", r"\1", pys)
    return "".join(furi).strip(), "".join(side), pys


def highlight(text, target):
    if target and target in text:
        return text.replace(target, f'<span class="t">{target}</span>', 1)
    return text


# ---------- note type ----------
FIELDS = ["ID", "Level", "Headword", "Sense", "Variants", "Pinyin", "Zhuyin", "SpokenPinyin",
          "SpokenZhuyin", "HeadwordRuby", "HeadwordSide", "Meaning", "Sentence", "SentenceRuby",
          "SentenceSide", "SentencePinyin", "SentenceMeaning", "Note", "WordAudio", "SentenceAudio"]

CSS = r"""
.card { --bg:#fbfaf7; --fg:#1d1d1f; --mute:#6b6b70; --line:#e3e1db; --accent:#c2410c; --chip:#efece6;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--fg);
  text-align:center; font-size:18px; line-height:1.45; padding:16px 12px; }
.nightMode.card, .night_mode .card, .card.nightMode { --bg:#1c1c1e; --fg:#ececee; --mute:#9a9aa0; --line:#38383c;
  --accent:#fb923c; --chip:#2c2c2e; }
.zh { font-family: "Noto Sans TC","Noto Sans CJK TC","PingFang TC","Microsoft JhengHei","Heiti TC",sans-serif; }
.prompt { color:var(--mute); font-size:14px; letter-spacing:.04em; text-transform:uppercase; margin:4px 0 14px; }
.big { font-size:30px; }
.head { font-size:56px; line-height:1.2; margin:6px 0; }
.sense { font-size:14px; color:var(--mute); vertical-align:super; margin-left:2px; }
.variants { color:var(--mute); font-size:15px; }
.reading { font-size:22px; margin:2px 0; }
.zhuyin { font-size:20px; color:var(--mute); }
.spoken { font-size:14px; color:var(--mute); }
.spoken b { color:var(--fg); font-weight:600; }
.meaning { font-size:22px; margin:10px 0; }
.sent { font-size:26px; margin:14px 0 2px; }
.sent-py { font-size:15px; color:var(--mute); }
.sent-en { font-size:17px; margin-top:4px; }
.t { color:var(--accent); }
.note { font-size:14px; color:var(--mute); margin-top:14px; font-style:italic; }
.level { display:inline-block; font-size:12px; color:var(--mute); background:var(--chip); border-radius:99px;
  padding:1px 9px; margin-top:16px; }
hr#answer { border:0; border-top:1px solid var(--line); margin:16px 0; }
.box { border:1px solid var(--line); border-radius:12px; padding:10px 12px; margin:14px auto; max-width:30em; }
/* B: ruby zhuyin above */
ruby rt { font-size:.42em; color:var(--mute); }
.sent ruby { margin:0 1px; }
/* C: zhuyin beside each character, Taiwan textbook style */
.zc { display:inline-flex; align-items:center; margin:0 1px; }
.zc .zy { writing-mode:vertical-rl; text-orientation:upright; font-size:.36em; line-height:1.05; letter-spacing:0;
  color:var(--mute); margin-left:1px; }
.zc.t .h { color:var(--accent); }
.pn { display:inline-block; }
.c-root .zy, .c-root .c-py, .c-root .c-ex { display:none; }
.c-root.show-zy .zy { display:inline; }
.c-root.show-py .c-py { display:block; }
.c-root.show-ex .c-ex { display:block; }
.toggles { margin-top:18px; display:flex; gap:8px; justify-content:center; }
.toggles button { font:inherit; font-size:14px; border:1px solid var(--line); background:transparent; color:var(--mute);
  border-radius:99px; padding:4px 14px; }
.toggles button.on { background:var(--fg); color:var(--bg); border-color:var(--fg); }
details { margin-top:10px; font-size:14px; color:var(--mute); }
"""

HEAD = '<div class="head zh" lang="zh-TW">{{Headword}}{{#Sense}}<span class="sense">{{Sense}}</span>{{/Sense}}</div>' \
       '{{#Variants}}<div class="variants zh" lang="zh-TW">also: {{Variants}}</div>{{/Variants}}'
SPOKEN = '{{#SpokenPinyin}}<div class="spoken">spoken: <b>{{SpokenPinyin}}</b> · {{SpokenZhuyin}}</div>{{/SpokenPinyin}}'
LEVEL = '<div class="level">TBCL {{Level}}</div>'

# A: classic word card, everything visible on the back, zhuyin as its own line
A_BACK = f"""<hr id=answer>
{HEAD}
<div class="reading">{{{{Pinyin}}}}</div>
<div class="zhuyin zh" lang="zh-TW">{{{{Zhuyin}}}}</div>
{SPOKEN}
<div class="meaning">{{{{Meaning}}}}</div>
{{{{WordAudio}}}}
<div class="sent zh" lang="zh-TW">{{{{Sentence}}}}</div>
<div class="sent-py">{{{{SentencePinyin}}}}</div>
<div class="sent-en">{{{{SentenceMeaning}}}}</div>
{{{{SentenceAudio}}}}
{{{{#Note}}}}<div class="note">{{{{Note}}}}</div>{{{{/Note}}}}
{LEVEL}"""
A_TEMPLATES = [
    ("Listening", '{{#WordAudio}}<div class="prompt">Listen — what does it mean?</div>{{WordAudio}}{{/WordAudio}}',
     '{{FrontSide}}' + A_BACK),
    ("Speaking", '<div class="prompt">Say it in Mandarin</div><div class="meaning big">{{Meaning}}</div>',
     '{{FrontSide}}' + A_BACK),
    ("Reading", '<div class="prompt">What does it mean?</div>' + HEAD.split('{{#Variants}}')[0],
     A_BACK),
]

# B: sentence-first; zhuyin above characters (Anki's built-in furigana filter)
B_BACK = f"""<hr id=answer>
<div class="sent zh" lang="zh-TW">{{{{furigana:SentenceRuby}}}}</div>
<div class="sent-py">{{{{SentencePinyin}}}}</div>
<div class="sent-en">{{{{SentenceMeaning}}}}</div>
{{{{SentenceAudio}}}}
<div class="box">
  <div class="big zh" lang="zh-TW">{{{{furigana:HeadwordRuby}}}}{{{{#Sense}}}}<span class="sense">{{{{Sense}}}}</span>{{{{/Sense}}}}</div>
  <div class="reading">{{{{Pinyin}}}}</div>
  {SPOKEN}
  <div class="meaning">{{{{Meaning}}}}</div>
  {{{{WordAudio}}}}
  {{{{#Variants}}}}<div class="variants zh" lang="zh-TW">also: {{{{Variants}}}}</div>{{{{/Variants}}}}
</div>
{{{{#Note}}}}<div class="note">{{{{Note}}}}</div>{{{{/Note}}}}
{LEVEL}"""
B_TEMPLATES = [
    ("Listening", '{{#WordAudio}}<div class="prompt">Listen — what does it mean?</div>{{WordAudio}}{{/WordAudio}}',
     '{{FrontSide}}' + B_BACK),
    ("Speaking", '<div class="prompt">Say the whole sentence in Mandarin</div>'
                 '<div class="sent-en big">{{SentenceMeaning}}</div>'
                 '<details><summary>hint: key word</summary>{{Meaning}}</details>',
     '<div class="prompt">Say the whole sentence in Mandarin</div><div class="sent-en big">{{SentenceMeaning}}</div>' + B_BACK),
]

# C: minimal; extras behind toggle buttons remembered on the device (localStorage)
C_JS = """<script>
(function(){
  var root=document.getElementById('c-root'); if(!root) return;
  var defs={py:true,zy:false,ex:false};
  function get(k){try{var v=localStorage.getItem('twproto_'+k);return v===null?defs[k]:v==='1';}catch(e){return defs[k];}}
  function set(k,v){try{localStorage.setItem('twproto_'+k,v?'1':'0');}catch(e){}}
  ['py','zy','ex'].forEach(function(k){
    var on=get(k), b=document.getElementById('btn-'+k);
    root.classList.toggle('show-'+k,on); if(b){b.classList.toggle('on',on);
    b.onclick=function(){on=!on;root.classList.toggle('show-'+k,on);b.classList.toggle('on',on);set(k,on);};}
  });
})();
</script>"""
C_BACK = f"""<hr id=answer>
<div id="c-root" class="c-root">
  <div class="head zh" lang="zh-TW">{{{{HeadwordSide}}}}{{{{#Sense}}}}<span class="sense">{{{{Sense}}}}</span>{{{{/Sense}}}}</div>
  <div class="c-py reading">{{{{Pinyin}}}}</div>
  <div class="c-py">{SPOKEN}</div>
  <div class="meaning">{{{{Meaning}}}}</div>
  {{{{WordAudio}}}}
  <div class="c-ex">
    <div class="sent zh" lang="zh-TW">{{{{SentenceSide}}}}</div>
    <div class="c-py sent-py">{{{{SentencePinyin}}}}</div>
    <div class="sent-en">{{{{SentenceMeaning}}}}</div>
    {{{{SentenceAudio}}}}
    {{{{#Note}}}}<div class="note">{{{{Note}}}}</div>{{{{/Note}}}}
  </div>
  <div class="toggles">
    <button id="btn-py" class="tappable">拼音 pinyin</button>
    <button id="btn-zy" class="tappable">注音 zhuyin</button>
    <button id="btn-ex" class="tappable">例句 example</button>
  </div>
  {LEVEL}
</div>
{C_JS}"""
C_TEMPLATES = [
    ("Listening", '{{#WordAudio}}<div class="prompt">Listen — what does it mean?</div>{{WordAudio}}{{/WordAudio}}',
     '{{FrontSide}}' + C_BACK),
    ("Speaking", '<div class="prompt">Say it in Mandarin</div><div class="meaning big">{{Meaning}}</div>',
     '{{FrontSide}}' + C_BACK),
]

VARIANTS = [
    ("A", "Classic (everything shown)", A_TEMPLATES),
    ("B", "Sentence-first (zhuyin above)", B_TEMPLATES),
    ("C", "Minimal with toggles (zhuyin beside)", C_TEMPLATES),
]


def build(audio_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    colpath = os.path.join(out_dir, "PROTOTYPE-wipe-me.anki2")
    for p in os.listdir(out_dir):
        if p.startswith("PROTOTYPE-wipe-me"):
            q = os.path.join(out_dir, p)
            shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    col = Collection(colpath)
    mm = col.models

    media = {}
    for n in NOTES:
        if n["audio"]:
            src = os.path.join(audio_dir, f"tocfl-tts-{n['audio']}.mp3")
            name = f"twproto_{n['audio']}.mp3"
            shutil.copy(src, os.path.join(col.media.dir(), name))
            media[n["id"]] = name

    parent = col.decks.id("Taiwan Mandarin PROTOTYPE")
    for key, label, templates in VARIANTS:
        m = mm.new(f"TW Prototype {key} – {label}")
        for f in FIELDS:
            mm.add_field(m, mm.new_field(f))
        for name, q, a in templates:
            t = mm.new_template(name)
            t["qfmt"], t["afmt"] = q, a
            mm.add_template(m, t)
        m["css"] = CSS
        mm.add(m)
        m = mm.by_name(m["name"])
        did = col.decks.id(f"Taiwan Mandarin PROTOTYPE::{key} {label}")
        for n in NOTES:
            hr, hs, _ = annotate(n["head"], n["head_syl"])
            sr, ss, sp = annotate(n["sentence"], n["sent_syl"], n["target"])
            note = col.new_note(m)
            vals = dict(ID=n["id"], Level=n["level"], Headword=n["head"], Sense=n.get("sense", ""),
                        Variants=n["variants"], Pinyin=n["pinyin"], Zhuyin=n["zhuyin"],
                        SpokenPinyin=n["spoken_pinyin"], SpokenZhuyin=n["spoken_zhuyin"],
                        HeadwordRuby=hr, HeadwordSide=hs, Meaning=n["meaning"],
                        Sentence=highlight(n["sentence"], n["target"]),
                        SentenceRuby=sr, SentenceSide=ss, SentencePinyin=sp,
                        SentenceMeaning=n["sent_en"], Note=n["note"],
                        WordAudio=f"[sound:{media[n['id']]}]" if n["id"] in media else "",
                        SentenceAudio="")
            for k, v in vals.items():
                note[k] = v
            note.guid = f"twproto-{key}-{n['id']}"
            col.add_note(note, did)

    out = os.path.join(out_dir, "Taiwan-Mandarin-PROTOTYPE.apkg")
    col.export_anki_package(out_path=out, limit=DeckIdLimit(parent),
                            options=ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=False,
                                                             with_media=True, legacy=False))
    write_preview(col, os.path.join(out_dir, "preview.html"))
    col.close()
    print("wrote", out)


def write_preview(col, path):
    """Static preview of every card, rendered by Anki itself (scripts and audio inert)."""
    parts = []
    for cid in col.find_cards('deck:"Taiwan Mandarin PROTOTYPE"', order="c.nid, c.ord"):
        c = col.get_card(cid)
        nt = c.note_type()
        q = re.sub(r"\[anki:play:.:\d+\]", '<span class="play">▶︎</span>', c.question())
        a = re.sub(r"\[anki:play:.:\d+\]", '<span class="play">▶︎</span>', c.answer())
        a = re.sub(r"<script>.*?</script>", "", a, flags=re.S)
        a = a.replace('class="c-root"', 'class="c-root show-py"')
        title = f"{nt['name'].split('–')[0].strip()} · {c.template()['name']} · {c.note()['Headword']}"
        parts.append(f'<section data-v="{nt["name"][13]}"><h3>{html.escape(title)}</h3><div class="pair">'
                     f'<div class="card">{q}</div><div class="card">{a}</div></div></section>')
    css = CSS.replace(".card {", ".card { border:1px solid #ddd; border-radius:14px; flex:1; min-width:260px;")
    page = f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Card layout prototype</title><style>{css}
body{{margin:0;padding:16px;font-family:system-ui;background:#f3f1ec}} h3{{font-size:13px;color:#555;margin:22px 0 6px}}
.pair{{display:flex;gap:12px;flex-wrap:wrap}} .play{{display:inline-block;border:1px solid #bbb;border-radius:50%;width:28px;height:28px;line-height:28px}}
nav{{position:sticky;top:0;background:#f3f1ec;padding:6px 0;z-index:2}} nav button{{margin-right:6px}}</style>
<nav>Show: <button onclick="f('')">all</button><button onclick="f('A')">A</button><button onclick="f('B')">B</button><button onclick="f('C')">C</button></nav>
{''.join(parts)}
<script>function f(v){{document.querySelectorAll('section').forEach(s=>s.style.display=(!v||s.dataset.v==v)?'':'none')}}</script>"""
    open(path, "w", encoding="utf-8").write(page)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
