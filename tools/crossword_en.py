"""English crossword, proof of concept: the keyboard becomes A-Z and the three practice-stage-1 words are English.

The crossword is a kana crossword whose hints are search suggestions. The keyboard is the 83-entry
504_CROSSWORD_CHAR table, and stage cells hold those characters as strings, so the A-Z keys go in the first 26 slots
(the other 57 become blank keys) and each English word brings its own suggestion words, hit counts and comments.
Only stage 1 ("Practice: Vegetables": LEEK across, BEET and OKRA down) is converted so far; every other stage still
holds kana and cannot be played with this keyboard.
"""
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
