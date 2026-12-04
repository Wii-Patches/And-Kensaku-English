"""English Word Chain: put the stages of quiz/shiritori.json (tools/shiritori_gen.py) into upd/Puzzle.tr2.
Each stage keeps its layout (109_SHIRITORI_FIELDnnn); the cards, their readings (read out by the helper calls), the
hint title, the hit count of every card combination (KUMI/HITS) and the quota (NORMA) are replaced."""
import json
import os

from kana import kana


def puzzle(t, root):
    S = {s.name: s for s in t.sections}
    for st in json.load(open(os.path.join(root, "quiz", "shiritori.json"), encoding="utf-8"))["stages"]:
        k = "%03d" % st["n"]
        cards = [("*" if i + 1 == st["hub"] else "") + w.title() for i, w in enumerate(st["cards"])]
        S["109_SHIRITORI_TEFUDA" + k].entries[:] = [[i + 1, w] for i, w in enumerate(cards)]
        S["109_SHIRITORI_TEFUDA_YOMI" + k].entries[:] = [[i + 1, kana(w.lstrip("*"))] for i, w in enumerate(cards)]
        S["109_SHIRITORI_THEMA" + k].entries[:] = [[1, st["title"]]]
        S["109_SHIRITORI_KUMI" + k].entries[:] = [[i + 1, c + [0] * (4 - len(c))] for i, c in enumerate(st["kumi"])]
        S["109_SHIRITORI_HITS" + k].entries[:] = [[i + 1, [h]] for i, h in enumerate(st["hits"])]
        for e in S["109_SHIRITORI_NORMA" + k].entries:
            e[1] = str(st["norma"])
        # the answer notes are for the Japanese phrases
        S["109_SHIRITORI_SETUMEI_IDX" + k].entries[:] = []
        S["109_SHIRITORI_SETUMEI_MOJI" + k].entries[:] = []
