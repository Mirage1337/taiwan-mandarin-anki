"""The note type: fields, card types, styling. Layout is prototype v2 (approved).

FIELDS and CARD_TYPES are frozen once Release 1 is public (ADR 0008): adding, removing,
renaming or reordering them breaks updates for every user.

Any change to this file's templates or CSS must bump CHANGED, or users won't get it.
The build refuses to run if the templates no longer match TEMPLATES_HASH.
"""
import hashlib
import json

NAME = "Taiwan Mandarin"
ID = 1797206400000          # fixed forever: Anki matches note types by id on import
CHANGED = "2026-12-14"      # note type modification date; bump when templates or CSS change
TEMPLATES_HASH = "547dd6dd03ed"

FIELDS = [
    "ID",               # t0004 / s001 (ADR 0006)
    "Headword",         # first written form, plain
    "Sense",            # TBCL sense number (本1 -> 1), else empty
    "Variants",         # other forms and spellings, HTML
    "Pinyin",           # citation reading (TBCL)
    "Zhuyin",           # citation reading (TBCL)
    "SpokenPinyin",     # TBCL (變) form
    "SpokenZhuyin",
    "HeadwordHTML",     # headword with zhuyin beside each character
    "Meaning",
    "Sentence",         # example sentence, target word marked
    "SentenceHTML",     # sentence with zhuyin beside each character
    "SentencePinyin",
    "SentenceMeaning",  # English, target in bold
    "Note",
    "WordAudio",
    "SentenceAudio",
    "AudioCredit",      # where the audio comes from / who recorded it
    "Level",            # "TBCL 1", "TBCL 4 · early", "Spoken Taiwan"
    "Status",           # review status: drafted / spot-checked / reviewed
    "Extra",            # reserved, empty for now
]

CSS = r"""
.card { --bg:#fbfaf7; --fg:#1d1d1f; --mute:#6b6b70; --line:#e3e1db; --accent:#c2410c; --chip:#efece6;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--fg);
  text-align:center; font-size:18px; line-height:1.45; padding:16px 12px; }
.nightMode.card, .night_mode .card, .card.nightMode { --bg:#1c1c1e; --fg:#ececee; --mute:#9a9aa0; --line:#38383c;
  --accent:#fb923c; --chip:#2c2c2e; }
.zh { font-family: "Noto Sans TC","Noto Sans CJK TC","PingFang TC","Microsoft JhengHei","Heiti TC",sans-serif; }
.prompt { color:var(--mute); font-size:14px; letter-spacing:.04em; text-transform:uppercase; margin:4px 0 14px; }
.sub { color:var(--mute); font-size:15px; margin-top:12px; }
.noaudio { color:var(--mute); font-size:14px; margin-top:6px; }
.noaudio .py { color:var(--fg); font-size:22px; }
.big { font-size:30px; }
.ctx { font-size:17px; color:var(--mute); margin-top:18px; }
.ctx b { color:var(--fg); }
.head { font-size:56px; line-height:1.2; margin:6px 0; }
.sense { font-size:14px; color:var(--mute); vertical-align:super; margin-left:2px; }
.variants { color:var(--mute); font-size:15px; }
.reading { font-size:22px; margin:2px 0; }
.spoken { font-size:14px; color:var(--mute); }
.spoken b { color:var(--fg); font-weight:600; }
.meaning { font-size:22px; margin:10px 0; }
.sent { font-size:26px; margin:14px 0 2px; }
.sent-py { font-size:15px; color:var(--mute); }
.sent-en { font-size:17px; margin-top:4px; }
.t { color:var(--accent); }
.note { font-size:14px; color:var(--mute); margin-top:14px; font-style:italic; }
.extra { font-size:14px; margin-top:10px; }
.level { display:inline-block; font-size:12px; color:var(--mute); background:var(--chip); border-radius:99px;
  padding:1px 9px; margin-top:16px; }
.credit { font-size:11px; color:var(--mute); margin-top:6px; }
hr#answer { border:0; border-top:1px solid var(--line); margin:16px 0; }
.zc { display:inline-flex; align-items:center; margin:0 1px; }
.zc .zy { writing-mode:vertical-rl; text-orientation:upright; font-size:.36em; line-height:1.05; letter-spacing:0;
  color:var(--mute); margin-left:1px; }
.zc.t .h { color:var(--accent); }
.pn { display:inline-block; }
.d-root .zy, .d-root .zy-inline { display:none; }
.d-root.show-zy .zy, .d-root.show-zy .zy-inline { display:inline; }
.toggles { margin-top:18px; display:flex; gap:8px; justify-content:center; }
.toggles button { font:inherit; font-size:14px; border:1px solid var(--line); background:transparent; color:var(--mute);
  border-radius:99px; padding:4px 14px; min-width:9em; }
.toggles button.on { background:var(--fg); color:var(--bg); border-color:var(--fg); }
"""

JS = """<script>
(function(){
  var root=document.getElementById('d-root'); if(!root) return;
  var KEY='twdeck_zhuyin', on=false;
  try{ on = localStorage.getItem(KEY)==='1'; }catch(e){}
  var b=document.getElementById('btn-zy');
  function apply(){ root.classList.toggle('show-zy',on); if(b){ b.classList.toggle('on',on); } }
  apply();
  if(b){ b.onclick=function(){ on=!on; apply(); try{ localStorage.setItem(KEY,on?'1':'0'); }catch(e){} }; }
})();
</script>"""


def _back(audio: bool) -> str:
    """Answer side shared by all card types. Listening already plays both clips on its front."""
    word_audio = "{{WordAudio}}" if audio else ""
    sent_audio = "{{SentenceAudio}}" if audio else ""
    return f"""<hr id=answer>
<div id="d-root" class="d-root">
  <div class="head zh" lang="zh-TW">{{{{HeadwordHTML}}}}{{{{#Sense}}}}<span class="sense">{{{{Sense}}}}</span>{{{{/Sense}}}}</div>
  {{{{#Variants}}}}<div class="variants zh" lang="zh-TW">also: {{{{Variants}}}}</div>{{{{/Variants}}}}
  <div class="reading">{{{{Pinyin}}}}</div>
  {{{{#SpokenPinyin}}}}<div class="spoken">spoken: <b>{{{{SpokenPinyin}}}}</b><span class="zy-inline zh"> · {{{{SpokenZhuyin}}}}</span></div>{{{{/SpokenPinyin}}}}
  <div class="meaning">{{{{Meaning}}}}</div>
  {word_audio}
  <div class="sent zh" lang="zh-TW">{{{{SentenceHTML}}}}</div>
  <div class="sent-py">{{{{SentencePinyin}}}}</div>
  <div class="sent-en">{{{{SentenceMeaning}}}}</div>
  {sent_audio}
  {{{{#Note}}}}<div class="note">{{{{Note}}}}</div>{{{{/Note}}}}
  {{{{#Extra}}}}<div class="extra">{{{{Extra}}}}</div>{{{{/Extra}}}}
  <div class="toggles"><button id="btn-zy" class="tappable">注音 zhuyin</button></div>
  <div class="level">{{{{Level}}}} · {{{{Status}}}}</div>
  {{{{#AudioCredit}}}}<div class="credit">{{{{AudioCredit}}}}</div>{{{{/AudioCredit}}}}
</div>
{JS}"""


LISTENING_FRONT = (
    '<div class="prompt">Listen</div>{{WordAudio}} {{SentenceAudio}}'
    '{{^WordAudio}}<div class="noaudio">No audio yet. Read it instead:'
    '<div class="py">{{Pinyin}}</div>{{SentencePinyin}}</div>{{/WordAudio}}'
    '<div class="sub">What does it mean? Say it back out loud.</div>'
)
SPEAKING_FRONT = (
    '<div class="prompt">Say it in Mandarin</div><div class="meaning big">{{Meaning}}</div>'
    '{{#SentenceMeaning}}<div class="ctx">as in: {{SentenceMeaning}}</div>{{/SentenceMeaning}}'
)
READING_FRONT = (
    '<div class="prompt">What does it mean? How is it said?</div>'
    '<div class="head zh" lang="zh-TW">{{Headword}}{{#Sense}}<span class="sense">{{Sense}}</span>{{/Sense}}</div>'
)

# (name, front, back). Order = card ordinal; Reading must stay third (the build moves ord 2).
CARD_TYPES = [
    ("Listening", LISTENING_FRONT, "{{FrontSide}}" + _back(audio=False)),
    ("Speaking", SPEAKING_FRONT, "{{FrontSide}}" + _back(audio=True)),
    ("Reading", READING_FRONT, "{{FrontSide}}" + _back(audio=True)),
]
READING_ORD = 2


def field_id(i: int) -> int:
    return ID + 100 + i


def template_id(i: int) -> int:
    return ID + 200 + i


def current_hash() -> str:
    blob = json.dumps([NAME, FIELDS, CARD_TYPES, CSS], ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]
