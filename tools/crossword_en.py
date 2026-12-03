"""English crossword, proof of concept: the keyboard becomes A-Z and the three practice-stage-1 words are English.

The crossword is a kana crossword whose hints are search suggestions. The keyboard is the 83-entry
504_CROSSWORD_CHAR table, and stage cells hold those characters as strings, so the A-Z keys go in the first 26 slots
(the other 57 become blank keys) and each English word brings its own suggestion words, hit counts and comments.
Stage 1 ("Practice: Vegetables": LEEK across, BEET and OKRA down) is written by hand; stages 2-5 (the "Basics") are
solved from word lists by solve(), which fits English words into each stage's original slots. Every other stage still
holds kana and cannot be played with this keyboard.
"""
import itertools
import string

STAGE1 = {  # grid rows (first 4 columns, the rest of each 24 are blank) and the words' hint data by suggest entry
    "rows": ["0B00", "0E0O", "LEEK", "0T0R", "000A"],
    "name": "Practice: Vegetables",
    "genre": "Vegetables",
    "suggest": {  # suggest entry -> (words, hits, comment indexes, comments)
        518: (["salad", "juice", "roasted", "pickled", "powder"], [6786, 5484, 6388, 5356, 5413], [2, 3, 10],
              ["Roasted beets taste sweet and earthy", "Pickled beets are a classic side dish", ""]),
        4: (["gumbo", "fried", "pickled", "slimy", "seeds"], [6785, 6740, 6682, 5889, 6450], [0, 4, 10],
            ["Okra is a classic ingredient in gumbo", "Okra seeds are easy to plant in warm weather", ""]),
        519: (["soup", "potato", "pie", "recipe", "pasta"], [7082, 6789, 6719, 7349, 5650], [3, 4, 10],
              ["Leek recipes range from soups to quiches", "Leeks and pasta make a quick dinner", ""]),
    },
}


def chars(t):
    """The keyboard: A-Z in slots 1-26, blank keys after."""
    for s in t.sections:
        if s.name == "504_CROSSWORD_CHAR":
            for e in s.entries:
                e[1] = string.ascii_uppercase[e[0] - 1] if e[0] <= 26 else ""


def puzzle(t):
    S = {s.name: s for s in t.sections}
    row = lambda r: [c for c in r] + [""] * (24 - len(r))
    for e, r in zip(S["504_CROSSWORD_STAGE1_ARRAY"].entries, STAGE1["rows"]):
        e[1] = row(r)
    S["504_CROSSWORD_STAGE1_NAME"].entries[0][1] = STAGE1["name"]
    for e in S["504_CROSSWORD_STAGE1_WORD_GENRE"].entries:
        e[1] = STAGE1["genre"]
    for sid, (words, hits, idx, comments) in STAGE1["suggest"].items():
        for name, val in (("SUGGEST_WORD_ARRAY", words), ("SUGGEST_WORD_YOMI_ARRAY", words), ("SUGGEST_HIT_ARRAY", hits),
                          ("STAGE_COMMENT_INDEX_ARRAY", idx), ("STAGE_COMMENT_STR_ARRAY", comments)):
            ent = next(e for e in S["504_CROSSWORD_" + name].entries if e[0] == sid)
            ent[1] = list(val)
    for n in STAGE_NAME:
        stage(S, n)


# word lists by genre; the first group of each is what the slot's original genre allows
SHOES = "SHOE BOOT BOOTS SANDAL SNEAKER SLIPPER CLOG LOAFER PUMP HEELS FLATS SOCKS".split()
CLOTHES = ("SHIRT SKIRT SOCKS SCARF JACKET COAT DRESS JEANS PANTS SHORTS BELT HAT CAP TIE VEST ROBE APRON SUIT GLOVES "
           "MITTEN BLOUSE HOODIE TIGHTS SWEATER BRA CAPE KILT SARI JERSEY PONCHO").split()
FOOD = ("BREAD CAKE SAUCE EGG CRAB PASTA SALAD SOUP PIZZA CURRY TOAST STEAK RICE BACON CHEESE YOGURT NOODLE BURGER SUSHI "
        "DONUT CANDY HONEY BUTTER COOKIE WAFFLE PIE TACO RAMEN TOMATO PEAS BEANS CORN HAM JAM TOFU").split()
FRUIT = ("APPLE GRAPE LEMON MANGO PEACH PLUM PEAR MELON BERRY CHERRY KIWI LIME FIG BANANA ORANGE PAPAYA COCONUT APRICOT "
         "GUAVA LYCHEE DATE OLIVE FIGS").split()
THEME = {"着るもの": CLOTHES + SHOES, "身につけるもの": CLOTHES + SHOES, "はきもの": SHOES, "食べ物": FOOD, "果実": FRUIT}
GENRE_EN = {"着るもの": "Clothing", "身につけるもの": "Wearables", "はきもの": "Footwear", "食べ物": "Food", "果実": "Fruit"}
STAGE_NAME = {2: "Basics 1: Clothing", 3: "Basics 2: Food", 4: "Basics 3: Fruit"}
SUGGEST = {  # generic search-suggestion words by theme
    "着るもの": ["size", "outfit", "pattern", "sale", "online"], "身につけるもの": ["size", "outfit", "pattern", "sale", "online"],
    "はきもの": ["size", "sale", "online", "cleaning", "brand"], "食べ物": ["recipe", "calories", "easy", "healthy", "near me"],
    "果実": ["juice", "tree", "benefits", "calories", "season"]}


def slots(S, n):
    """[(cells, genre, word id)] for stage n: each word's run of cells from its start, down (dir 0) or across (dir 1)."""
    g = lambda k: {e[0]: e[1] for e in S[f"504_CROSSWORD_STAGE{n}_{k}"].entries}
    grid = [e[1] for e in S[f"504_CROSSWORD_STAGE{n}_ARRAY"].entries]
    d, x, y, w, gn = (g(k) for k in ("DIR", "X", "Y", "WORD_ID", "WORD_GENRE"))
    out = []
    for i in d:
        cx, cy, cells = x[i][0], y[i][0], []
        step = (0, 1) if d[i][0] == 0 else (1, 0)
        while cy - 1 < len(grid) and cx - 1 < 24 and grid[cy - 1][cx - 1] not in ("0", ""):
            cells.append((cx, cy))
            cx, cy = cx + step[0], cy + step[1]
        out.append((cells, gn[i].split()[0], w[i][0]))
    return out


def solve(sl):
    """Assign each slot a distinct word of its genre that agrees at the crossings, or None."""
    order = sorted(range(len(sl)), key=lambda i: -len(sl[i][0]))
    letters, used, pick = {}, set(), {}

    def go(k):
        if k == len(order):
            return True
        cells, genre, _ = sl[order[k]]
        for word in THEME[genre]:
            if len(word) != len(cells) or word in used:
                continue
            if any(letters.get(c, ch) != ch for c, ch in zip(cells, word)):
                continue
            new = [c for c in cells if c not in letters]
            for c, ch in zip(cells, word):
                letters[c] = ch
            used.add(word)
            pick[order[k]] = word
            if go(k + 1):
                return True
            used.discard(word)
            for c in new:
                del letters[c]
        return False

    return (pick, letters) if go(0) else None


# Stage 4 holds 2-, 4- and 5-kana words (chestnut, durian, cherry); English fruit needs other lengths, so its slots
# are re-laid: (dir, x, y, length) for the three words, tried in order until words fit.
RELAYOUT = {4: [[(0, vx, 1, vl), (1, hx, 4, hl), (0, wx, wy, 5 - wy + 1)]
                for vx in (4, 3, 5) for vl in (5, 4) for hx in (1, 2) for hl in (5, 4) for wx in (2, 1, 3) for wy in (2, 3)
                if hx <= wx < hx + hl and hx <= vx < hx + hl and wx != vx]}


def cells_of(d, x, y, n):
    return [(x, y + i) if d == 0 else (x + i, y) for i in range(n)]


def stage(S, n):
    sl = slots(S, n)
    geom = None
    if n in RELAYOUT:
        for opt in RELAYOUT[n]:
            cand = [(cells_of(d, x, y, ln), sl[i][1], sl[i][2]) for i, (d, x, y, ln) in enumerate(opt)]
            if solve(cand):
                sl, geom = cand, opt
                break
    solved = solve(sl)
    assert solved, f"no English words fit stage {n}"
    pick, letters = solved
    if geom:
        for k, vals in zip(("DIR", "X", "Y"), zip(*[(d, x, y) for d, x, y, _ in geom])):
            for e, v in zip(S[f"504_CROSSWORD_STAGE{n}_{k}"].entries, vals):
                e[1] = [v]
        for e in S[f"504_CROSSWORD_STAGE{n}_ARRAY"].entries:
            e[1] = ["0" if c else "" for c in e[1]]
    grid = S[f"504_CROSSWORD_STAGE{n}_ARRAY"].entries
    for e in grid:
        y = e[0]
        e[1] = [letters.get((x + 1, y), "0" if c == "0" else "") if c else "" for x, c in enumerate(e[1])]
    S[f"504_CROSSWORD_STAGE{n}_NAME"].entries[0][1] = STAGE_NAME[n]
    sid = {e[0]: e[1][0] for e in S["504_CROSSWORD_SUGGEST_WORD_ID"].entries}
    entry = {v: k for k, v in sid.items()}
    for e in S[f"504_CROSSWORD_STAGE{n}_WORD_GENRE"].entries:
        e[1] = GENRE_EN[sl[e[0] - 1][1]]
    for i, (cells, genre, wid) in enumerate(sl):
        word, sug = pick[i], SUGGEST[genre]
        k = entry[wid]
        ent = lambda name: next(e for e in S["504_CROSSWORD_" + name].entries if e[0] == k)
        ent("SUGGEST_WORD_ARRAY")[1] = list(sug)
        ent("SUGGEST_WORD_YOMI_ARRAY")[1] = list(sug)
        idx = ent("STAGE_COMMENT_INDEX_ARRAY")[1]
        ent("STAGE_COMMENT_STR_ARRAY")[1] = [f'Many people search "{word.lower()} {sug[j]}"' if j < 5 else "" for j in idx]
