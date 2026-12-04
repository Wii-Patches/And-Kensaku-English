"""Generate English words for the crossword stages after the first five: quiz/crossword.json.
    python3 tools/crossword_gen.py <extracted disc>/files quiz/crossword.json
The stage grids and word slots stay as they are (a word is a run of cells, down or across). Each slot gets a distinct
English word of its length that agrees with the words crossing it, from crossword_words.txt, with that word's genre
as its hint. Slots that nothing from there fits get an ordinary dictionary word and the genre "Anything"."""
import collections
import json
import os
import random
import re
import sys

import crossword_en
from tr2 import Tr2

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = 6  # stages 1-5 are done by crossword_en.py


def load_words(path=os.path.join(HERE, "crossword_words.txt")):
    """([(word, genre)], {genre: five search words})"""
    words, sug, genre = [], {}, None
    for line in open(path, encoding="utf-8"):
        if line.startswith("## "):
            genre, s = line[3:].split("|")
            genre = genre.strip()
            sug[genre] = s.split()
        elif genre and not line.startswith("#"):
            words += [(w.upper(), genre) for w in line.split()]
    return list(dict.fromkeys(words)), sug


def dictionary(path="/usr/share/dict/words"):
    """Lower-case dictionary words of 2-12 letters, for slots the word lists cannot fill."""
    if not os.path.exists(path):
        return []
    return sorted({w.upper() for w in open(path).read().split() if re.fullmatch(r"[a-z]{2,12}", w)})


class Index:
    """Words by length, with the words that have a letter at a position, to find those that fit a pattern fast."""
    def __init__(self, words, extra):
        self.words = [(w, g) for w, g in words] + [(w, "Anything") for w in extra]
        self.by_len = collections.defaultdict(list)
        self.at = collections.defaultdict(set)
        for i, (w, _) in enumerate(self.words):
            self.by_len[len(w)].append(i)
            for p, ch in enumerate(w):
                self.at[(len(w), p, ch)].add(i)

    def fit(self, n, known):
        """Words of length n with letter ch at position p for each (p, ch) of known."""
        sets = sorted((self.at[(n, p, ch)] for p, ch in known), key=len)
        ids = set(sets[0]).intersection(*sets[1:]) if sets else self.by_len[n]
        return [self.words[i] for i in ids]


def solve(sl, index, rng, budget=3000):
    """{slot: (word, genre)} or None. sl: [(cells, ...)]. Always fills the slot with the fewest candidates next."""
    letters, used, pick, left = {}, set(), {}, [budget]

    def cands(i):
        cells = sl[i][0]
        known = [(p, letters[c]) for p, c in enumerate(cells) if c in letters]
        return [(w, g) for w, g in index.fit(len(cells), known) if w not in used]

    def go():
        todo = [i for i in range(len(sl)) if i not in pick]
        if not todo:
            return True
        left[0] -= 1
        if left[0] < 0:
            return False
        options = {i: cands(i) for i in todo}
        i = min(todo, key=lambda i: len(options[i]))
        cells, opts = sl[i][0], options[i]
        rng.shuffle(opts)
        opts.sort(key=lambda wg: wg[1] == "Anything")  # curated words first
        for w, g in opts[:12]:
            new = [c for c in cells if c not in letters]
            for c, ch in zip(cells, w):
                letters[c] = ch
            used.add(w)
            pick[i] = (w, g)
            if go():
                return True
            used.discard(w)
            del pick[i]
            for c in new:
                del letters[c]
        return False

    return dict(pick) if go() else None


def main(files, out):
    t = Tr2(open(os.path.join(files, "upd", "Puzzle.tr2"), "rb").read())
    S = {s.name: s for s in t.sections}
    words, sug = load_words()
    curated, full = Index(words, []), Index(words, dictionary())
    result = {}
    for n in range(FIRST, 81):
        sl = crossword_en.slots(S, n)
        sol = None
        for seed in range(60):
            sol = solve(sl, curated if seed < 20 else full, random.Random(seed))
            if sol:
                break
        assert sol, f"stage {n}: nothing fits"
        result[n] = [[sol[i][0], sol[i][1]] for i in range(len(sl))]
        print(n, len(sl), collections.Counter(g for _, g in result[n]).most_common(3), flush=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"search": {**sug, "Anything": ["meaning", "examples", "definition", "uses", "origin"]},
                   "stages": result}, f, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
