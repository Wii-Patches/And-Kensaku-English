"""Fill the Word Chain layouts (the original stages' cell patterns) with English words from shiritori_phrases.txt.
    python3 tools/shiritori_solve.py <shiri.json>   # prints a solution per stage
The layouts come from the disc's Puzzle.tr2 (109_SHIRITORI_FIELDnnn): cards are numbered, a number can fill several cells,
and every pair of neighbouring cells (left to right, top to bottom) must read as an English phrase."""
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_themes(path=os.path.join(HERE, "shiritori_phrases.txt")):
    """{title: set of (head, tail)} from the phrase file."""
    themes, pairs = {}, None
    for line in open(path, encoding="utf-8"):
        if line.startswith("## "):
            pairs = themes.setdefault(line[3:].strip(), set())
        elif not line.startswith("#") and ":" in line:
            head, tails = line.split(":", 1)
            for t in tails.split():
                if t != "x" and " " not in head.strip():
                    pairs.add((head.strip(), t))
    return themes


def edges(field):
    """Directed edges between card numbers: left to right and top to bottom neighbours."""
    e = set()
    for r, row in enumerate(field):
        for c, v in enumerate(row):
            if v and c + 1 < 3 and row[c + 1]:
                e.add((v, row[c + 1]))
            if v and r + 1 < len(field) and field[r + 1][c]:
                e.add((v, field[r + 1][c]))
    return e


def solve(field, pairs, banned=(), rng=None, tries=2000, use=None):
    rng = rng or random.Random(0)
    E = edges(field)
    ids = sorted({v for row in field for v in row if v})
    succ, pred = collections.defaultdict(set), collections.defaultdict(set)
    for a, b in pairs:
        succ[a].add(b)
        pred[b].add(a)
    words = sorted({w for p in pairs for w in p} - set(banned))
    # order: highest-degree card first, then neighbours of placed ones
    deg = collections.Counter()
    for a, b in E:
        deg[a] += 1
        deg[b] += 1
    order = [max(ids, key=lambda i: deg[i])]
    while len(order) < len(ids):
        rest = [i for i in ids if i not in order]
        order.append(max(rest, key=lambda i: (sum(1 for a, b in E if (a == i and b in order) or (b == i and a in order)), deg[i])))
    assign = {}
    budget = [tries * 50]

    def cands(i):
        dom = None
        for a, b in E:
            if a == i and b in assign:
                s = pred[assign[b]]
            elif b == i and a in assign:
                s = succ[assign[a]]
            else:
                continue
            dom = set(s) if dom is None else dom & s
        dom = set(words) if dom is None else dom
        dom -= set(assign.values())
        dom &= set(words)
        dom = sorted(dom)
        rng.shuffle(dom)
        dom.sort(key=lambda w: (use or {}).get(w, 0))  # prefer words earlier stages did not use
        return dom

    def go(k):
        if k == len(order):
            return True
        budget[0] -= 1
        if budget[0] < 0:
            return False
        i = order[k]
        for w in cands(i):
            assign[i] = w
            if go(k + 1):
                return True
            del assign[i]
        return False

    return dict(assign) if go(0) else None


def solve_all(stages, themes, seeds=8):
    """[(theme title, {card number: word})] per stage, a theme at a time, least used first."""
    tuse, wuse, out = collections.Counter(), collections.Counter(), []
    union = {p for t in themes.values() for p in t}
    for st in stages:
        field, sol, title = st[3], None, None
        for title in sorted(themes, key=lambda t: (tuse[t], t)):
            for seed in range(seeds):
                sol = solve(field, themes[title], rng=random.Random(seed), tries=300, use=wuse)
                if sol:
                    break
            if sol:
                break
        if not sol:  # no single theme fits the layout: any phrases will do
            title = "Word Chain"
            for seed in range(seeds * 4):
                sol = solve(field, union, rng=random.Random(seed), tries=600, use=wuse)
                if sol:
                    break
        assert sol, f"stage {st[0]}: no solution"
        tuse[title] += 1
        wuse.update(sol.values())
        out.append((title, sol))
    return out


if __name__ == "__main__":
    stages = json.load(open(sys.argv[1]))
    for st, (title, sol) in zip(stages, solve_all(stages, load_themes())):
        print(st[0], title, sol)
