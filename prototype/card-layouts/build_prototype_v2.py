"""PROTOTYPE v2: one proposed layout, one zhuyin toggle, optional Reading subdeck. Throwaway.

Changes after v1 feedback:
- Pinyin and example sentence are always shown; the only toggle is zhuyin.
- Speaking card shows the English sentence as context, so ambiguous meanings ("still" vs "also") are clear.
- Reading cards live in their own subdeck with a preset of 0 new cards/day (off until the user turns it on).
- Notes sit in level subdecks (Level 1, 1*, 2, 2*).

Run:  python -I build_prototype_v2.py <audio-samples-dir> <out-dir>
"""
import os
import shutil
import sys

from anki.collection import Collection, DeckIdLimit, ExportAnkiPackageOptions

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_prototype import CSS as V1_CSS, FIELDS, annotate, highlight  # noqa: E402
from content import NOTES  # noqa: E402

CSS = V1_CSS + r"""
.sub { color:var(--mute); font-size:15px; margin-top:12px; }
.ctx { font-size:17px; color:var(--mute); margin-top:18px; }
.ctx b { color:var(--fg); }
.d-root .zy, .d-root .zy-inline { display:none; }
.d-root.show-zy .zy, .d-root.show-zy .zy-inline { display:inline; }
.toggles button { min-width:9em; }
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

BACK = f"""<hr id=answer>
<div id="d-root" class="d-root">
  <div class="head zh" lang="zh-TW">{{{{HeadwordSide}}}}{{{{#Sense}}}}<span class="sense">{{{{Sense}}}}</span>{{{{/Sense}}}}</div>
  {{{{#Variants}}}}<div class="variants zh" lang="zh-TW">also: {{{{Variants}}}}</div>{{{{/Variants}}}}
  <div class="reading">{{{{Pinyin}}}}</div>
  {{{{#SpokenPinyin}}}}<div class="spoken">spoken: <b>{{{{SpokenPinyin}}}}</b><span class="zy-inline zh"> · {{{{SpokenZhuyin}}}}</span></div>{{{{/SpokenPinyin}}}}
  <div class="meaning">{{{{Meaning}}}}</div>
  {{{{WordAudio}}}}
  <div class="sent zh" lang="zh-TW">{{{{SentenceSide}}}}</div>
  <div class="sent-py">{{{{SentencePinyin}}}}</div>
  <div class="sent-en">{{{{SentenceMeaning}}}}</div>
  {{{{SentenceAudio}}}}
  {{{{#Note}}}}<div class="note">{{{{Note}}}}</div>{{{{/Note}}}}
  <div class="toggles"><button id="btn-zy" class="tappable">注音 zhuyin</button></div>
  <div class="level">TBCL {{{{Level}}}}</div>
</div>
{JS}"""

TEMPLATES = [
    ("Listening",
     '{{#WordAudio}}<div class="prompt">Listen</div>{{WordAudio}}'
     '<div class="sub">What does it mean? Say it back out loud.</div>{{/WordAudio}}',
     "{{FrontSide}}" + BACK),
    ("Speaking",
     '<div class="prompt">Say it in Mandarin</div><div class="meaning big">{{Meaning}}</div>'
     '{{#SentenceMeaning}}<div class="ctx">as in: {{SentenceMeaning}}</div>{{/SentenceMeaning}}',
     "{{FrontSide}}" + BACK),
    ("Reading",
     '<div class="prompt">What does it mean? How is it said?</div>'
     '<div class="head zh" lang="zh-TW">{{Headword}}{{#Sense}}<span class="sense">{{Sense}}</span>{{/Sense}}</div>',
     "{{FrontSide}}" + BACK),
]

ROOT = "Taiwan Mandarin PROTOTYPE v2"
LEVEL_DECKS = {"1": "1 · Level 1", "1*": "2 · Level 1*", "2": "3 · Level 2", "2*": "4 · Level 2*"}
READING_DECK = f"{ROOT}::9 · Reading (optional)"


def build(audio_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    colpath = os.path.join(out_dir, "PROTOTYPE-v2-wipe-me.anki2")
    for p in os.listdir(out_dir):
        if p.startswith("PROTOTYPE-v2-wipe-me"):
            q = os.path.join(out_dir, p)
            shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    col = Collection(colpath)
    mm = col.models

    m = mm.new("TW Prototype v2")
    for f in FIELDS:
        mm.add_field(m, mm.new_field(f))
    for name, q, a in TEMPLATES:
        t = mm.new_template(name)
        t["qfmt"], t["afmt"] = q, a
        mm.add_template(m, t)
    m["css"] = CSS
    mm.add(m)
    m = mm.by_name("TW Prototype v2")

    root = col.decks.id(ROOT)
    reading = col.decks.id(READING_DECK)
    conf_id = col.decks.add_config_returning_id("Taiwan Mandarin – Reading (off: set new cards/day to turn on)")
    conf = col.decks.get_config(conf_id)
    conf["new"]["perDay"] = 0
    col.decks.save(conf)
    d = col.decks.get(reading)
    d["conf"] = conf_id
    col.decks.save(d)

    for n in NOTES:
        name = f"twproto_{n['audio']}.mp3" if n["audio"] else ""
        if name:
            shutil.copy(os.path.join(audio_dir, f"tocfl-tts-{n['audio']}.mp3"), os.path.join(col.media.dir(), name))
        _, hs, _ = annotate(n["head"], n["head_syl"])
        sr, ss, sp = annotate(n["sentence"], n["sent_syl"], n["target"])
        note = col.new_note(m)
        vals = dict(ID=n["id"], Level=n["level"], Headword=n["head"], Sense=n.get("sense", ""),
                    Variants=n["variants"], Pinyin=n["pinyin"], Zhuyin=n["zhuyin"],
                    SpokenPinyin=n["spoken_pinyin"], SpokenZhuyin=n["spoken_zhuyin"],
                    HeadwordRuby="", HeadwordSide=hs, Meaning=n["meaning"],
                    Sentence=highlight(n["sentence"], n["target"]), SentenceRuby=sr, SentenceSide=ss,
                    SentencePinyin=sp, SentenceMeaning=n["sent_en"], Note=n["note"],
                    WordAudio=f"[sound:{name}]" if name else "", SentenceAudio="")
        for k, v in vals.items():
            note[k] = v
        note.guid = f"twproto2-{n['id']}"
        col.add_note(note, col.decks.id(f"{ROOT}::{LEVEL_DECKS[n['level']]}"))
        col.set_deck([c.id for c in note.cards() if c.ord == 2], reading)

    out = os.path.join(out_dir, "Taiwan-Mandarin-PROTOTYPE-v2.apkg")
    col.export_anki_package(out_path=out, limit=DeckIdLimit(root),
                            options=ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=True,
                                                             with_media=True, legacy=False))
    col.close()
    print("wrote", out)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
