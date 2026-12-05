# And-Kensaku English Patch

An English translation of **And-Kensaku** (Wii, Japan, `RK3J01`): the game's text, and its quiz
questions rewritten in English with real search-hit counts, so "which gets more hits?" still has an
answer.

The patch is applied to your own copy of the game: give the patcher your `.wbfs` or `.iso` and it
writes a patched copy next to it. Nothing from the game is included in this repository.

![And-Kensaku](assets/logo.png)

## Status

Applied and checked on the Japanese disc: `wit verify` passes on the result, every translated file in
it is identical to the build output, and no other file on the disc changes. The English quiz update
also works over the network with [yawfc](https://github.com/quatric/yawfc).

**What the patch does to the disc:**

- the text tables in [`text/`](text) are translated into the disc's own files (`.rz` files are recompressed)
- the quiz in [`quiz/`](quiz) (the blog quiz and the Dotch "which gets more hits?" quiz) replaces the
  Japanese questions in `Phrase.tr2`; the game's question ids, picking weights and voice clips stay valid
- the update data is signed again, and the disc's phrase serial is raised so that **existing saves take
  the English tables** instead of keeping their Japanese copy
- only the game's data partition is kept (as with other `wit`-based patchers here): the disc's update partition is dropped

## Installing

### Patch your disc

You need a dump of your own game as a `.wbfs` or `.iso`. Download the patcher for your system from
the releases page or the latest CI run (it bundles [Wiimms ISO Tool](https://wit.wiimm.de/)), and
drop the image on its window. It takes about a minute and about 2 GB of free space next to the disc.

By default it writes `<name> (English).wbfs` beside the original and never touches the original.
Tick *Replace the original* (or pass `--in-place`) to replace it instead, keeping `<name>.bak`:
USB loaders look for `/wbfs/<Title> [ID6]/<ID6>.wbfs`, so a renamed file can stop them launching the game.

Running from source needs Python 3 with tkinter and `wit` on your `PATH`:

```bash
pip install tkinterdnd2
python3 tools/gui.py
```

Command line:

```bash
python3 tools/patcher.py "And-Kensaku (Japan).wbfs" [-o out.wbfs] [--in-place] [--wit /path/to/wit]
```

The patcher refuses other games, and discs that are not the stock And-Kensaku. It never uses the
network: the quiz's hit counts come from `quiz/hits.json`.

## Translating

```bash
wit extract "And-Kensaku (Japan).wbfs" disc --psel data
python3 tools/text.py extract disc/files text/        # writes text/<table>.json, one "en" per Japanese string
python3 tools/build.py disc out                        # out/files = every changed file; out/disc boots in Dolphin
python3 tools/check.py                                 # the tests (no game files needed)
```

[`tools/text.py`](tools/text.py) lists the placeholders to keep. Quiz questions are in
[`quiz/`](quiz) and are described in [`tools/andkensaku_quiz.py`](tools/andkensaku_quiz.py); new hit counts
are fetched with `tools/andkensaku_hits.py` (Wikipedia, or Google through SerpApi when `SERPAPI_KEY` is
set) and cached in `quiz/hits.json`. Commit that file: the patcher only reads it.

## Building the app

CI (`.github/workflows/build-gui.yml`) runs the tests and builds the patcher for macOS (universal),
Linux and Windows on every push, each bundling the matching `wit` build (GPLv2; `wit-gpl-2.0.txt` ships
alongside it); tagged pushes attach the apps to a release. Locally: `pip install pyinstaller tkinterdnd2`
and `tools/build_gui.sh`.

## Credits

- **Wiimm** — [wit / Wiimms ISO Tools](https://wit.wiimm.de/), used to unpack and rebuild the disc.
- The patcher and GUI follow [ACCF-Patch](https://github.com/Wii-Patches/ACCF-Patch) and
  [Fluidity-Patch](https://github.com/Wii-Patches/Fluidity-Patch).
- And-Kensaku is © its publisher. The logo is from the Fictional Crossover Wiki.

No support will be provided for this tool.

Copyright (c) 2026 quatric


---

## Contact

- Discord: https://discord.gg/GDsUqK498S
