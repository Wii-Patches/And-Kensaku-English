"""Generate the English Word Chain stages: quiz/shiritori.json.
    python3 tools/shiritori_gen.py <extracted disc>/files quiz/shiritori.json [<hit count cache>]
The 80 stages' layouts (109_SHIRITORI_FIELDnnn in upd/Puzzle.tr2) stay as they are. Each stage gets English cards
(shiritori_solve.py fills the layout from shiritori_phrases.txt) and a search hit count for every phrase the cards can
make: all ordered pairs, plus the three- and four-card lines the layout has. A stage's quota (NORMA) is what its layout scores.
Counts come from tools/andkensaku_hits.py (Google through SerpApi with SERPAPI_KEY, else Wikipedia), cached in the third argument."""
import itertools
import json
import os
import sys

import shiritori_solve
from andkensaku_hits import Hits, g16, from_g16
from tr2 import Tr2

STAGES = 80


def read_stages(puzzle_tr2):
    t = Tr2(open(puzzle_tr2, "rb").read())
    S = {s.name: s for s in t.sections}
    out = []
    for n in range(1, STAGES + 1):
        k = "%03d" % n
        field = [v for _, v in S["109_SHIRITORI_FIELD" + k].entries]
        cards = [v for _, v in S["109_SHIRITORI_TEFUDA" + k].entries]
        hub = next(i + 1 for i, c in enumerate(cards) if c.startswith("*"))
        out.append({"n": n, "field": field, "hub": hub, "cards": len(cards)})
    return out


def lines(field):
    """The card-number lines of a layout: runs of neighbouring cells, left to right and top to bottom."""
    cells = {(r, c): v for r, row in enumerate(field) for c, v in enumerate(row) if v}
    out = []
    for (r, c), v in cells.items():
        if (r, c - 1) not in cells:
            run, cc = [v], c
            while (r, cc + 1) in cells:
                cc += 1
                run.append(cells[(r, cc)])
            out.append(run)
        if (r - 1, c) not in cells:
            run, rr = [v], r
            while (rr + 1, c) in cells:
                rr += 1
                run.append(cells[(rr, c)])
            out.append(run)
    return [r for r in out if len(r) > 1]


def sub_lines(run):
    return [run[i:i + n] for n in (2, 3, 4) for i in range(len(run) - n + 1)]


def combos(field, ids):
    """Every card combination the stage has a hit count for: all ordered pairs, and the layout's longer lines."""
    out = [list(p) for p in itertools.permutations(ids, 2)]
    for run in lines(field):
        out += [s for s in sub_lines(run) if len(s) > 2 and s not in out]
    # a line can be laid in either order and the game looks the order up: the reversed ones are listed too (0 hits, as in the original)
    return out + [s[::-1] for s in out if len(s) > 2 and s[::-1] not in out]


def main(files, out, cache=None):
    stages = read_stages(os.path.join(files, "upd", "Puzzle.tr2"))
    solved = shiritori_solve.solve_all([[s["n"], 0, 0, s["field"]] for s in stages], shiritori_solve.load_themes())
    hits = Hits(cache or out + ".cache")
    result = []
    for s, (title, sol) in zip(stages, solved):
        ids = sorted(sol)
        word = {i: sol[i] for i in ids}
        kumi, counts = [], []
        for c in combos(s["field"], ids):
            kumi.append(c)
            counts.append(hits[" ".join(word[i] for i in c)] if c[::-1] not in kumi else 0)
        score = sum(from_g16(g16(n)) for c, n in zip(kumi, counts)
                    if any(c == sub for run in lines(s["field"]) for sub in sub_lines(run)))
        result.append({"n": s["n"], "title": title, "hub": s["hub"], "field": s["field"], "cards": [word[i] for i in ids], "kumi": kumi,
                       "hits": [g16(n) for n in counts], "norma": score})
        hits.save()
        print(s["n"], title, [word[i] for i in ids], score, flush=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"stages": result}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
