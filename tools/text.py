"""Extract And-Kensaku's text tables for translation, and apply translations back.

    python3 tools/text.py extract <extracted disc>/files text/

writes text/<table>.json for every tr2 table with Japanese text (data tables excepted):
    {"files": [...], "strings": [{"ja": "...", "en": "", "at": "SECTION:id"}, ...]}
Each distinct Japanese string appears once per table; "at" is where it first occurs. An empty "en" leaves
the string as it is, and "<empty>" makes it an empty string. Keep the game's placeholders: ｱ ｲ ｳ ｺ ｻ ｼ ｧ (values and names), ㌫...ﾀ (highlight),
㌢ ㌔ (game names), ​ (line-break hint); \n is a line break.
"""
import json
import os
import re
import sys

import lz
import pres
from tr2 import Tr2

# Tables that are game data rather than display text, or developer test tables.
SKIP = {
    "ID000_tvm_user_dic",  # the kana input method's user dictionary
    "ID000_share_jp_hyphenation",  # Japanese line-breaking rules
    "ID504_crossword_char",  # kana for the crossword grid
    "ID109_shiritori_stages", "ID109_shiritori_stage003",  # kana word-chain puzzles
    "Burari_Manual", "Elicitation", "ID901_title_text", "IDuser_yui_text", "Sample2_2",
    "Sample_VarrayText.noxls", "test_ticker_text",
}
JP = re.compile(r"[぀-ヿ㐀-鿿！-ﾟ]")


def res_files(root):
    for d, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            if f.endswith((".res", ".res.rz")):
                yield os.path.relpath(os.path.join(d, f), root)


def load(path):
    data = open(path, "rb").read()
    return pres.Pres(lz.decompress(data) if path.endswith(".rz") else data)


def tables(p):
    for (name, typ) in p.members:
        if typ == "tr2" and name not in SKIP and p.get(name, typ):
            yield name


# The update data in files/upd (word lists and quiz content), signed by Sign.dat.
UPD = ["Double00", "Double01", "Double02", "Misc", "Phrase", "Puzzle"]
UPD_TEXT = ["Misc", "Phrase", "Puzzle"]
# Kana readings feed the helper calls' speech, and the crossword and word-chain puzzles are built from kana.
# The Dotch and blog quizzes come from yawfc's English questions instead (see tools/build.py).
# "entry" is the kana-kanji converter's user dictionary (paired with "reading"): the game asserts
# in tvmConstructUserDic if an entry isn't Japanese.
UPD_SKIP = re.compile(r"YOMI|reading|CROSSWORD|SHIRITORI|DOTCH|BLOG|^entry$")
# Puzzle holds kana-based word-chain and crossword data; only the stage names and genre labels are translated.
PUZZLE_SKIP = re.compile(r"^(?!\w*_(NAME|WORD_GENRE)$)")
UPD_SKIPS = {"Puzzle": PUZZLE_SKIP}
# Sign.dat holds an HMAC-SHA1 of each full-size file, in UPD order, keyed with the words at 0x804a00a0 in
# main.dol XORed with 95**5 (wordUpdateCheckSignature).
SIGN_KEYS = [bytes.fromhex(k) for k in (
    "364a80662b0ce163a0823662de3c8ed1", "c66eb6aa7bbceacb120c1562800ad087", "0b12eec869fecf48f9bb91c09a663ae3",
    "4c3302ff5c67cd83e10f1f758dc39f46", "6ac705da746a4072b8f55948d393a93b", "850cfdcbbd41a8befc69b471197a6af3")]


def collect(t, skip=None):
    """The distinct Japanese strings of tr2 table t, as {"ja", "en", "at"} records."""
    strings, seen = [], set()
    for s in t.sections:
        if skip and skip.search(s.name):
            continue
        for vid, v in s.entries:
            for i, x in enumerate(v if isinstance(v, list) and v and isinstance(v[0], str) else [v]):
                if isinstance(x, str) and JP.search(x) and x not in seen:
                    seen.add(x)
                    at = f"{s.name}:{vid}" + (f"[{i}]" if isinstance(v, list) else "")
                    strings.append({"ja": x, "en": "", "at": at})
    return strings


def translate(t, m, skip=None):
    """Replace the strings of tr2 table t found in m."""
    for s in t.sections:
        if skip and skip.search(s.name):
            continue
        for e in s.entries:
            v = e[1]
            if isinstance(v, str) and v in m:
                e[1] = m[v]
            elif isinstance(v, list) and v and isinstance(v[0], str) and any(x in m for x in v):
                e[1] = [m.get(x, x) for x in v]


def sign(upd):
    """Sign.dat for the six update files (name -> full-size data)."""
    import hashlib
    import hmac
    return b"".join(hmac.new(k, upd[n], hashlib.sha1).digest() for k, n in zip(SIGN_KEYS, UPD)).ljust(0x4000, b"\0")


def extract(root, out):
    found = {}
    for rel in res_files(root):
        p = load(os.path.join(root, rel))
        for name in tables(p):
            if name in found:
                found[name]["files"].append(rel)
                continue
            strings = collect(Tr2(p.get(name, "tr2")))
            if strings:
                found[name] = {"files": [rel], "strings": strings}
    for name in UPD_TEXT:
        rel = f"upd/{name}.tr2"
        found["upd_" + name] = {"files": [rel], "strings": collect(Tr2(open(os.path.join(root, rel), "rb").read()), UPD_SKIPS.get(name, UPD_SKIP))}
    os.makedirs(out, exist_ok=True)
    for name, t in found.items():
        path = os.path.join(out, name + ".json")
        if os.path.exists(path):  # keep translations already made
            old = {s["ja"]: s["en"] for s in json.load(open(path, encoding="utf-8"))["strings"]}
            for s in t["strings"]:
                s["en"] = old.get(s["ja"], "")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(f"{len(found)} tables, {sum(len(t['strings']) for t in found.values())} strings")


# The game wraps lines per character, but breaks at the last U+200B on a line when there is one
# (0x800a5d98/0x800a5ec4 in main.dol), so a U+200B after every space gives word wrap.
# The Message Board letters go through the system's own renderer instead.
NOWRAP = {"ID911_main_message_text"}
# Robot speech bubbles wrap on their own; line breaks placed for the Japanese text only get in the way.
REFLOW = re.compile(r"ID403_teacher_text|ID\w+_robo_text")


def wrappable(en, reflow=False):
    if reflow:
        en = en.replace("\n", " ")
    return re.sub(" (?!\u200b)", " \u200b", en)


def translations(text_dir):
    """table name -> {ja: en} for every translated string."""
    out = {}
    for f in sorted(os.listdir(text_dir)):
        if f.endswith(".json"):
            t = json.load(open(os.path.join(text_dir, f), encoding="utf-8"))
            reflow = bool(REFLOW.fullmatch(f[:-5]))
            fix = (lambda en: en) if f[:-5] in NOWRAP else (lambda en: wrappable(en, reflow))
            out[f[:-5]] = {s["ja"]: "" if s["en"] == "<empty>" else fix(s["en"]) for s in t["strings"] if s["en"]}
    return out


def apply(p, tr):
    """Translate the tables of Pres archive p in place; True if anything changed."""
    changed = False
    for name in list(tables(p)):
        m = tr.get(name)
        if not m:
            continue
        t = Tr2(p.get(name, "tr2"))
        translate(t, m)
        blob = t.build()
        if blob != p.get(name, "tr2"):
            p.set(name, "tr2", blob)
            changed = True
    key = ("ID000_share_jp_hyphenation", "tr2")
    if key in p.members and p.get(*key):
        # Lists of characters that may not end (1) or start (2) a line. ASCII " is in both, which in
        # English splits any quoted word that ends a line; quotes open and close with the same mark.
        t = Tr2(p.get(*key))
        for e in t.sections[0].entries:
            e[1] = e[1].replace('"', "")
        p.set(*key, t.build())
        changed = True
    return changed


if __name__ == "__main__":
    if sys.argv[1:2] == ["extract"]:
        extract(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
