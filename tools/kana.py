"""English text as katakana, for the readings the game's Japanese speech engine (Toshiba CLT-TTS) says aloud.
Latin letters get read the Japanese way (spelled out, or as romaji), so every reading is written as the katakana
a Japanese speaker would use for the English sound: "ice cream" -> アイス クリーム.
Words come from quiz/kana.json; one that is not there is worked out with espeak-ng (developers only, see tools/kana_gen.py)."""
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
ROOT = getattr(sys, "_MEIPASS", None) or os.path.dirname(HERE)  # as in build.py: quiz/ sits next to the exe when frozen
CACHE = os.path.join(ROOT, "quiz", "kana.json")
_words = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}

# espeak-ng IPA (en-us) -> romaji-ish pieces; "-" is a long vowel mark
PHONES = [
    ("tʃ", "ch"), ("dʒ", "j"), ("aɪ", "ai"), ("aʊ", "au"), ("ɔɪ", "oi"), ("eɪ", "ei"), ("oʊ", "o-"), ("əʊ", "o-"),
    ("ɪɹ", "ia"), ("ɛɹ", "ea"), ("ʊɹ", "ua"), ("ɑːɹ", "a-"), ("ɔːɹ", "o-"), ("ɜːɹ", "a-"), ("iː", "i-"), ("uː", "u-"),
    ("ɑː", "a-"), ("ɔː", "o-"), ("ɜː", "a-"), ("ɚ", "a-"), ("ɜ", "a-"), ("ᵻ", "i"), ("ɪ", "i"), ("ɛ", "e"), ("æ", "a"),
    ("ɑ", "a"), ("ɐ", "a"), ("ʌ", "a"), ("ə", "a"), ("ɔ", "o"), ("ɒ", "o"), ("ʊ", "u"), ("i", "i"), ("u", "u"), ("e", "e"),
    ("o", "o"), ("a", "a"), ("θ", "s"), ("ð", "z"), ("ʃ", "sh"), ("ʒ", "j"), ("ŋ", "N"), ("ɡ", "g"), ("ɹ", "r"), ("ɾ", "t"),
    ("l", "r"), ("j", "y"), ("x", "h"), ("ʔ", ""), ("ː", "-"),
]
# consonant + vowel -> kana; a bare consonant gets the vowel Japanese puts after it
ROW = {"": "アイウエオ", "k": "カキクケコ", "g": "ガギグゲゴ", "s": "サシスセソ", "z": "ザジズゼゾ", "t": "タチツテト", "d": "ダヂヅデド",
       "n": "ナニヌネノ", "h": "ハヒフヘホ", "b": "バビブベボ", "p": "パピプペポ", "m": "マミムメモ", "y": "ヤイユエヨ", "r": "ラリルレロ",
       "w": "ワイウエヲ"}
SPECIAL = {"ti": "ティ", "tu": "トゥ", "di": "ディ", "du": "ドゥ", "fa": "ファ", "fi": "フィ", "fu": "フ", "fe": "フェ", "fo": "フォ",
           "va": "ヴァ", "vi": "ヴィ", "vu": "ヴ", "ve": "ヴェ", "vo": "ヴォ", "wi": "ウィ", "we": "ウェ", "wo": "ウォ", "wu": "ウ",
           "sha": "シャ", "shi": "シ", "shu": "シュ", "she": "シェ", "sho": "ショ", "cha": "チャ", "chi": "チ", "chu": "チュ",
           "che": "チェ", "cho": "チョ", "ja": "ジャ", "ji": "ジ", "ju": "ジュ", "je": "ジェ", "jo": "ジョ", "ye": "イェ",
           "si": "シ", "zi": "ジ", "hu": "フ", "tsu": "ツ"}
AFTER = {"t": "o", "d": "o", "ch": "i", "j": "i", "sh": "u", "f": "u", "v": "u", "h": "u"}  # others take u


def _romaji(ipa):
    out, i = "", 0
    ipa = re.sub(r"[ˈˌ‍]", "", ipa)
    while i < len(ipa):
        for k, v in PHONES:
            if ipa.startswith(k, i):
                out += v
                i += len(k)
                break
        else:
            out += ipa[i]
            i += 1
    return out


def _kana(rom):
    rom = re.sub(r"m(?=[bp])", "N", rom)  # campfire: ン before b/p
    rom = re.sub(r"N(?=[aiueo])", "Ng", rom)  # singer: the g is not written
    out, i = "", 0
    while i < len(rom):
        m = re.match(r"(sh|ch|ts|[bdfghjkmnprstvwyz]?)([aiueo-]?)", rom[i:])
        c, v = m.group(1), m.group(2)
        if rom[i] == "N":
            out, i = out + "ン", i + 1
        elif rom[i] == "-":
            out, i = out + "ー", i + 1
        elif not c and not v:
            i += 1
        elif c == "n" and not v:
            out, i = out + "ン", i + 1
        else:
            if not v:
                v = AFTER.get(c, "u")
                # a short vowel before a final stop: ッ (truck -> トラック)
                if c in ("k", "p", "t", "d", "g", "b", "ch") and i + len(c) == len(rom) and i and rom[i - 1] in "aiueo" \
                        and (i == 1 or rom[i - 2] not in "aiueo-"):
                    out += "ッ"
            if c == "ts":
                out += "ツ" if v == "u" else {"a": "ツァ", "i": "ツィ", "e": "ツェ", "o": "ツォ"}[v]
            else:
                out += SPECIAL.get(c + v) or ROW[c]["aiueo".index(v)]
            i += len(m.group(0)) if m.group(2) else len(c)
    return out


def espeak(word):
    assert not getattr(sys, "frozen", False), f"{word!r} is missing from quiz/kana.json"
    ipa = subprocess.run(["espeak-ng", "-q", "--ipa", "-v", "en-us", word], capture_output=True, text=True, check=True).stdout
    return _kana(_romaji(ipa.strip().replace("\n", " ")))


def word_kana(w):
    if w not in _words:
        _words[w] = espeak(w)
    return _words[w]


def kana(s):
    """Katakana for the English words of s; kana, kanji and punctuation stay as they are."""
    return re.sub(r"[A-Za-z0-9][A-Za-z0-9'.]*", lambda m: word_kana(m.group(0).lower()), s)


def save():
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(_words.items())), f, ensure_ascii=False, indent=0)
        f.write("\n")
