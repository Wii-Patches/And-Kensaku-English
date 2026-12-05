"""Redraw the Japanese lettering in the game's text banners (CI8 WIMG textures) in English, in the same style.

    python3 tools/text_graphics.py <disc files dir> [name ...]     # writes graphics/<name>.wimg and graphics/index.json

The banners share one look: a vertical colour gradient, a dark outline, a pale outer outline and a soft drop shadow.
`style()` measures that look on the original texture (outline rings by depth from the edge, the fill gradient row by
row, the shadow's colour and offset); `render()` sets the English text in the same size box and paints it with the
measured style; `wimg.quantize` gives it a new palette. The texture keeps its size, so Pres.set writes it in place.
SPEC lists the banners: member name -> English text (and a few per-banner tweaks).
"""
import hashlib
import json
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text
import wimg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "graphics")
FONTS = {"humming_m": "/Volumes/SSD/larsen/Fonts-Uninstalled/FOT-HummingStd-M.otf",
         "humming": "/Volumes/SSD/larsen/Fonts-Uninstalled/FOT-HummingStd-E.otf",  # the game's own typeface, extra bold
         "round": "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
         "black": "/System/Library/Fonts/Supplemental/Arial Black.ttf",
         "impact": "/System/Library/Fonts/Supplemental/Impact.ttf"}

# name -> dict(text, font, lines, squeeze (narrowest horizontal squeeze), bold (stroke px), dx, dy)
SPEC = {
    "t_102": dict(text="STAIR SEARCH"),
    "t_103": dict(text="STORAGE SEARCH"),
    "t_302": dict(text="BOMB SEARCH"),
    "t_401": dict(text="TODAY'S SEARCH"),
    # mixed textures: parts are (kind, x0, x1, text); kind "thin" = thin black lettering, "badge" = the orange outlined stamp.
    # The rows come from the original's pixels in that column slab. shadow_of = the blurred-shadow twin of another texture.
    "pp_result_win": dict(kind="pill", text="WIN!", box=(12, 7, 148, 49)),
    "pp_result_lose": dict(kind="pill", text="LOSE", box=(12, 7, 148, 49)),
    "pp_result_tie": dict(kind="pill", text="TIE", box=(12, 7, 148, 49)),
    # the wrist-strap warning shown at start-up
    "strap_text01": dict(kind="lines", bg=(248, 248, 248),
                         lines=[[("Make sure there are no people", (103, 103, 103))], [("or objects around you.", (103, 103, 103))]]),
    "strap_text02": dict(kind="lines", bg=(248, 248, 248), lines=[
        [("Put on the strap and tighten the ", (1, 160, 182)), ("stopper", (177, 8, 0)), (".", (1, 160, 182))],
        [("Grip firmly; do not let go or throw it.", (1, 160, 182))],
        [("We recommend using a Wii Remote Jacket.", (1, 160, 182))]]),
    "menu_gameselect_button_order": dict(kind="plate", text="ALL\nCLEAR!", box=(13, 14, 51, 44), clear=(6, 12, 58, 46), ink=(110, 40, 0),
                                         ring=(255, 238, 180), W=1),
    "sommelier_logo": dict(kind="glow", text="Recommended Games", box=(80, 5, 560, 50), clear=(60, 0, 580, 56), colors=((250, 250, 235), (222, 222, 160)),
                           font="/Volumes/SSD/larsen/Fonts-Uninstalled/SF-Pro-Rounded-Light.otf"),
    "sommelier_logo_s": dict(kind="glow", text="Sommelier's Picks", box=(52, 4, 250, 27), colors=((250, 250, 235), (222, 222, 160)),
                             font="/Volumes/SSD/larsen/Fonts-Uninstalled/SF-Pro-Rounded-Light.otf"),
    "manual_502_2p3p": dict(kind="shot", items=[  # the Dotch "How to Play" picture
        dict(erase=(80, 19, 182, 32), src=77, box=(84, 20, 176, 31), text="Which gets more hits?", fill=(235, 235, 235),
             outline=(40, 40, 40), stroke=1),
        dict(erase=(92, 47, 163, 63), src=78, box=(96, 48, 160, 62), text='"Tokyo Eats"', fill=(30, 30, 30), font="humming"),
        dict(erase=(92, 95, 163, 112), src=78, box=(96, 98, 160, 111), text='"Osaka Eats"', fill=(30, 30, 30), font="humming"),
        dict(erase=(20, 149, 80, 159), src=84, box=(22, 150, 76, 158), text="Lv.1 Clear Goal", fill=(235, 150, 25),
             outline=(60, 35, 0), stroke=1),
        dict(erase=(20, 160, 70, 171), src=84, box=(22, 161, 66, 169), text="3 more to go", fill=(230, 230, 230),
             outline=(30, 30, 30), stroke=1)]),
    "manual_502_4p_01": dict(kind="shot", items=[
        dict(erase=(50, 12, 114, 21), src=46, box=(52, 13, 111, 20), text="Which gets more hits?", fill=(235, 235, 235),
             outline=(40, 40, 40), stroke=1),
        dict(erase=(13, 99, 50, 107), src=52, box=(14, 100, 49, 106), text="Lv.1 Clear Goal", fill=(235, 150, 25),
             outline=(60, 35, 0), stroke=1),
        dict(erase=(13, 107, 50, 115), src=52, box=(14, 108, 41, 114), text="3 more to go", fill=(230, 230, 230),
             outline=(30, 30, 30), stroke=1),
        dict(erase=(46, 31, 116, 44), src=38, box=(50, 32, 112, 43), text='"I\'m hopeless"', fill=(30, 30, 30), font="humming"),
        dict(erase=(46, 63, 114, 74), src=44, box=(48, 64, 112, 73), text='"He\'s hopeless"', fill=(30, 30, 30), font="humming")]),
    "manual_502_4p_02": dict(kind="shot", items=[
        dict(erase=(50, 12, 114, 21), src=46, box=(52, 13, 111, 20), text="Which gets more hits?", fill=(235, 235, 235),
             outline=(40, 40, 40), stroke=1),
        dict(erase=(13, 99, 50, 107), src=52, box=(14, 100, 49, 106), text="Lv.1 Clear Goal", fill=(235, 150, 25),
             outline=(60, 35, 0), stroke=1),
        dict(erase=(13, 107, 50, 115), src=52, box=(14, 108, 41, 114), text="2 more to go", fill=(230, 230, 230),
             outline=(30, 30, 30), stroke=1),
        dict(erase=(46, 31, 115, 43), src=44, box=(48, 32, 112, 42), text='"I\'m done for"', fill=(30, 30, 30), font="humming"),
        dict(erase=(34, 63, 125, 74), src="row", box=(38, 64, 121, 73), text='"He\'s done for"', fill=(30, 30, 30), font="humming")]),
    "manual_502_5p": dict(kind="shot", items=[
        dict(erase=(64, 20, 192, 32), src=62, box=(67, 21, 188, 31), text="Analyzing hits...", fill=(225, 230, 220)),
        dict(erase=(18, 36, 190, 49), src="row", box=(20, 37, 160, 47), text='"Back to elementary school"', fill=(30, 25, 20), font="humming"),
        dict(erase=(195, 41, 239, 50), src="row", box=(197, 42, 237, 49), text="140,000hit", fill=(130, 20, 10)),
        dict(erase=(18, 100, 190, 113), src="row", box=(20, 101, 160, 111), text='"Back to middle school"', fill=(30, 25, 20), font="humming"),
        dict(erase=(195, 104, 239, 113), src="row", box=(197, 105, 237, 112), text="460,000hit", fill=(130, 20, 10)),
        dict(erase=(18, 48, 234, 61), src="dark", box=(19, 49, 232, 59), text="Most who want to go back to elementary", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 61, 234, 74), src="dark", box=(19, 62, 232, 72), text="school say the memories remain so fondly.", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 73, 219, 86), src="dark", box=(19, 74, 232, 84), text="Field trips, sports days and carefree play", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 84, 219, 97), src="dark", box=(19, 85, 232, 95), text="with friends stay vivid, perhaps only then.", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 112, 238, 125), src="dark", box=(19, 113, 232, 123), text="Compared with elementary school, the keywords", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 125, 238, 138), src="dark", box=(19, 126, 232, 136), text="unique to middle school are club activities and", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 137, 238, 150), src="dark", box=(19, 138, 232, 148), text="first love. Many said they want to do it all", fill=(85, 75, 70), align="left"),
        dict(erase=(18, 147, 238, 160), src="dark", box=(19, 148, 232, 158), text="again properly, or do what they couldn't then.", fill=(85, 75, 70), align="left")]),
    "san_text": dict(kind="blank"),  # the honorific さん after player names
    "t_shun": dict(kind="compose", parts=[("badge", 1, 121, "HOT"), ("thin", 141, 413, "SEARCH")]),
    "t_shun_2": dict(kind="compose", shadow_of="t_shun"),
    "t_shun_mini": dict(kind="compose", parts=[("badge", 38, 73, "HOT"), ("thin", 77, 148, "SEARCH")]),
    "t_401_new": dict(kind="compose", parts=[("thin", 0, 512, "TODAY'S SEARCH")]),
    "t_401_new_2": dict(kind="compose", shadow_of="t_401_new"),
    "t_401_mini": dict(kind="compose", parts=[("thin", 40, 182, "TODAY'S SEARCH")]),
    "no_step_start": dict(text="START!"),
    "shooting_countstart_start": dict(text="START!"),
    "time_up_text": dict(text="TIME UP!"),
    "timeup_logo": dict(text="TIME UP!"),
    "bingo_reach_new_logo": dict(text="REACH!"),
    "bingo_get_new_logo": dict(text="BINGO!"),
    "shuffle_text": dict(text="SHUFFLING!"),
    "tassei": dict(text="GOAL MET!"),
    "goal_text": dict(text="GOAL!"),
    "final_text": dict(text="FINAL"),
    "round_text_ch": dict(text="ROUND"),
    "shooting_goodlogo": dict(text="GOOD!"),
    "extension_text": dict(text="EXTRA"),
    "game_fin_text": dict(text="GAME OVER!"),
    "kaishi_text": dict(text="START!"),
    "kekka_text_big": dict(text="RESULTS"),
    "stage_text_ch": dict(text="STAGE"),
    "start_text": dict(text="START!"),
    "turn_fin_text": dict(text="ALL TURNS DONE!"),
    "tx_genre": dict(text="PICK A GENRE"),
    "round_fin_text": dict(text="ALL ROUNDS DONE!"),
    # lettering on a button: kind="plate" erases the box and sets the text black with a white outline
    "ok": dict(kind="plate", text="SEARCH", box=(49, 17, 102, 44)),
    "serach_startbutton": dict(kind="plate", inpaint=True, text="SEARCH", box=(8, 20, 58, 45)),
    "serach_startbutton_quarter": dict(kind="plate", inpaint=True, text="SEARCH", box=(51, 18, 95, 41)),
    "serach_startbutton_109": dict(kind="plate", inpaint=True, text="FIND", box=(16, 24, 46, 40)),
    "search_box": dict(kind="plate", text="FIND", box=(59, 11, 89, 27)),
    "search_balloon_font_fail": dict(text="FAIL"),
    "search_balloon_font_success": dict(text="SUCCESS!"),
    "fail": dict(text="FAIL"),
    "success_text": dict(text="SUCCESS!"),
    "success2": dict(text="GREAT!"),
    "start_kensaku": dict(text="START SEARCH!"),
}


def disc_dilate(cov, r):
    """Dilate an anti-aliased coverage image by a disc of radius r (union of shifted copies)."""
    out = cov
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if (dx or dy) and dx * dx + dy * dy <= r * r + 1:
                out = ImageChops.lighter(out, ImageChops.offset(cov, dx, dy))
    return out


def erode(mask):
    return mask.filter(ImageFilter.MinFilter(3))


def style(img):
    """Measure the banner look on the original RGBA image."""
    w, h = img.size
    px = img.load()
    mask = img.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    box = mask.getbbox()
    layers, cur = [], mask
    for _ in range(12):
        nxt = erode(cur)
        layers.append(ImageChops.subtract(cur, nxt))
        cur = nxt
    layers.append(cur)  # everything deeper
    pts = []  # per depth: its pixels
    for m in layers:
        mp = m.load()
        pts.append([(x, y) for y in range(h) for x in range(w) if mp[x, y]])
    top = max(k for k, p in enumerate(pts) if p)

    def mean(ps):
        return tuple(sum(px[x, y][i] for x, y in ps) / len(ps) for i in range(4))

    rings = [mean(p) if p else None for p in pts]
    deep = [q for p in pts[max(1, int(top * 0.6)):] for q in p]
    fill_all = mean(deep)
    W = top
    for k in range(1, top + 1):
        if max(abs(rings[k][i] - fill_all[i]) for i in range(3)) < 40:
            W = k
            break
    W = max(1, min(W, 6))
    # fill gradient: median colour per row of the pixels deeper than the outline, smoothed down the rows
    byrow = {}
    for p in pts[min(W + 2, top):]:
        for x, y in p:
            byrow.setdefault(y, []).append(px[x, y][:3])
    rows = {y: tuple(sorted(c[i] for c in cs)[len(cs) // 2] for i in range(3)) for y, cs in byrow.items()}
    ys = sorted(rows)
    sm = {y: tuple(sum(rows[k][i] for k in ys if abs(k - y) <= 5) / len([k for k in ys if abs(k - y) <= 5]) for i in range(3))
          for y in ys}
    # shadow: translucent pixels outside the mask
    n = sa = 0
    col = [0, 0, 0]
    for y in range(h):
        for x in range(w):
            a = px[x, y][3]
            if 8 <= a < 128 and not mask.getpixel((x, y)):
                n += 1
                sa += a
                for i in range(3):
                    col[i] += px[x, y][i]
    shadow = dict(color=tuple(c / n for c in col), alpha=sa / n) if n > 20 else None
    return dict(box=box, ibox=box, W=W, rings=rings[:W], rows=sm, shadow=shadow, size=(w, h))


def row_color(rows, y, y0, y1, t):
    """Fill colour at normalised height t (0 top .. 1 bottom) of the original text box [y0, y1]."""
    yy = y0 + t * (y1 - y0)
    ys = sorted(rows)
    if not ys:
        return (255, 255, 255)
    yy = min(max(yy, ys[0]), ys[-1])
    lo = max((k for k in ys if k <= yy), default=ys[0])
    hi = min((k for k in ys if k >= yy), default=ys[-1])
    if lo == hi:
        return rows[lo]
    f = (yy - lo) / (hi - lo)
    return tuple(rows[lo][i] * (1 - f) + rows[hi][i] * f for i in range(3))


def layout(st, txt, font_key, squeeze=0.85, bold=None):
    """Coverage image (size of the texture) holding the text, fitted into the original text box."""
    w, h = st["size"]
    x0, y0, x1, y1 = st["box"]
    W = st["W"]
    bw, bh = x1 - x0 - 2 * W, y1 - y0 - 2 * W  # the box for the glyph cores
    path = FONTS[font_key]
    best = None
    for size in range(bh * 2, 5, -1):
        f = ImageFont.truetype(path, size)
        sw = bold if bold is not None else max(1, size // 30)
        l, t, r, b = f.getbbox(txt, stroke_width=sw)
        tw, th = r - l, b - t
        if th > bh:
            continue
        if tw <= bw / squeeze * 1.0:
            best = (f, sw, l, t, tw, th)
            break
    f, sw, l, t, tw, th = best
    glyph = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(glyph).text((-l, -t), txt, font=f, fill=255, stroke_width=sw, stroke_fill=255)
    if tw > bw:
        glyph = glyph.resize((bw, th), Image.LANCZOS)
    cov = Image.new("L", (w + 24, h + 24), 0)
    gx = x0 + W + (bw - glyph.width) // 2 + 12
    gy = y0 + W + (bh - glyph.height) // 2 + 12
    cov.paste(glyph, (gx, gy))
    return cov, (gy - 12, gy - 12 + glyph.height)


def render(st, txt, font_key="humming", squeeze=0.85, bold=None):
    w, h = st["size"]
    cov, (gy0, gy1) = layout(st, txt, font_key, squeeze, bold)
    W = st["W"]
    pad = 12
    canvas = Image.new("RGBA", cov.size, (0, 0, 0, 0))

    def paint(layer_cov, rgb, a=1.0):
        layer = Image.new("RGBA", cov.size, tuple(int(c) for c in rgb) + (255,))
        al = layer_cov.point(lambda v: int(v * a))
        layer.putalpha(al)
        canvas.alpha_composite(layer)

    if st["shadow"]:
        sh = disc_dilate(cov, W).filter(ImageFilter.GaussianBlur(1.2))
        sh = ImageChops.offset(sh, 2, 3)
        paint(sh, st["shadow"]["color"], min(1.0, st["shadow"]["alpha"] / 70))
    for r, ring in enumerate(st["rings"]):
        paint(disc_dilate(cov, W - r), ring[:3], ring[3] / 255)
    # fill gradient painted row by row through the glyph coverage
    x0, y0, x1, y1 = st["ibox"] or st["box"]
    fill = Image.new("RGBA", cov.size, (0, 0, 0, 0))
    fp = fill.load()
    for y in range(cov.height):
        t = (y - gy0 - pad) / max(1, gy1 - gy0)
        t = min(max(t, 0), 1)
        c = tuple(int(v) for v in row_color(st["rows"], y0, y0, y1, t))
        for x in range(cov.width):
            fp[x, y] = c + (255,)
    fill.putalpha(cov)
    canvas.alpha_composite(fill)
    return canvas.crop((pad, pad, pad + w, pad + h))


def plate(img, spec):
    """Button lettering: erase spec["box"] by interpolating the plate colour down each column, then set the text."""
    x0, y0, x1, y1 = spec["box"]
    out = img.copy()
    px = out.load()
    cx0, cy0, cx1, cy1 = spec.get("clear", spec["box"])  # the lettering may be set in a smaller box than it is erased from
    if spec.get("inpaint"):
        # the plate has a magnifier behind the lettering: erase only the dark lettering and its white outline, then
        # fill those pixels from their neighbours so the lens and handle stay intact
        mask = {(x, y) for x in range(cx0, cx1) for y in range(cy0, cy1) if sum(px[x, y][:3]) < 330}
        mask = {(x + i, y + j) for x, y in mask for i in range(-2, 3) for j in range(-2, 3)
                if cx0 <= x + i < cx1 and cy0 <= y + j < cy1}
        while mask:
            done = {}
            for x, y in mask:
                ns = [px[x + i, y + j] for i in (-1, 0, 1) for j in (-1, 0, 1) if (x + i, y + j) not in mask and 0 <= x + i < out.width and 0 <= y + j < out.height]
                if ns:
                    done[(x, y)] = tuple(sum(n[k] for n in ns) // len(ns) for k in range(4))
            for p, c in done.items():
                px[p] = c
            mask -= set(done)
    else:
        for x in range(cx0, cx1):
            a, b = px[x, cy0 - 1], px[x, cy1]
            for y in range(cy0, cy1):
                t = (y - cy0 + 1) / (cy1 - cy0 + 1)
                px[x, y] = tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(4))
    ink, ring, W = spec.get("ink", (12, 12, 12)), spec.get("ring", (255, 255, 255)), spec.get("W", 2)
    rows = spec["text"].split("\n")  # one line per equal slice of the box
    for i, line in enumerate(rows):
        ya, yb = y0 + (y1 - y0) * i // len(rows), y0 + (y1 - y0) * (i + 1) // len(rows)
        st = dict(box=(x0, ya, x1, yb), ibox=(x0, ya, x1, yb), W=W, size=img.size, shadow=None,
                  rings=[tuple(ring) + (255,)] * W, rows={ya: ink, yb: ink})
        out.alpha_composite(render(st, line, spec.get("font", "humming"), spec.get("squeeze", 0.85), 0))
    return out


THIN_FONT = "/Volumes/SSD/larsen/Fonts-Uninstalled/ARIALLGT.TTF"
INK = (5, 5, 5)


def thin_cov(size, box, txt, track=0.14, font=None):
    """Thin, widely tracked lettering (the games' thin black captions) fitted and centred in box; an L coverage image."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    for fs in range(int(bh * 1.4), 5, -1):
        f = ImageFont.truetype(font or THIN_FONT, fs)
        xs = [f.getlength(txt[:i]) + i * track * fs for i in range(len(txt))]  # prefix lengths keep the kerning
        tw = f.getlength(txt) + (len(txt) - 1) * track * fs
        if tw <= bw and f.getbbox(txt)[3] - f.getbbox(txt)[1] <= bh * 0.8:
            break
    cov = Image.new("L", size, 0)
    d = ImageDraw.Draw(cov)
    top = min(f.getbbox(c)[1] for c in txt if c.strip())
    bot = max(f.getbbox(c)[3] for c in txt if c.strip())
    x, y = x0 + (bw - tw) / 2, y0 + (bh - (bot - top)) / 2 - top
    for c, dx in zip(txt, xs):
        d.text((x + dx, y), c, font=f, fill=255)
    return cov


def compose(img, spec):
    """Re-letter a mixed texture part by part; the effects (outlined gradient badge, thin ink) follow the original."""
    out = img.copy()
    A = img.getchannel("A")
    for kind, x0, x1, txt in spec["parts"]:
        y0, y1 = (A.crop((x0, 0, x1, img.height)).point(lambda v: 255 if v > 24 else 0).getbbox() or (0, 0, 0, 0))[1::2]
        box = (x0, y0, x1, y1)
        out.paste((0, 0, 0, 0), box)
        if kind == "badge":
            crop = img.crop(box)
            part = render(style(crop), txt)
            out.alpha_composite(part, (x0, y0))
        else:
            cov = thin_cov(img.size, box, txt)
            ink = Image.new("RGBA", img.size, INK + (255,))
            ink.putalpha(cov)
            out.alpha_composite(ink)
    return out


def shadow(img):
    """The blurred shadow twin: the same shapes as a soft dark blob (measured on the originals: blur 2, alpha x0.45)."""
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.45))
    out = Image.new("RGBA", img.size, INK + (0,))
    out.putalpha(a)
    return out


def lines(img, spec):
    """Re-set a paragraph texture (flat paper, plain ink): spec["lines"] is a list of lines of (text, colour) runs.
    The largest size at which every line fits is used; lines are left aligned, as the originals were."""
    w, h = img.size
    pad = spec.get("pad", 4)
    path = spec.get("font", FONTS["humming_m"])
    for size in range(h, 5, -1):
        f = ImageFont.truetype(path, size)
        widths = [sum(f.getlength(t) for t, _ in ln) for ln in spec["lines"]]
        if max(widths) <= w - 2 * pad and len(widths) * size * 1.25 <= h - 2 * pad:
            break
    out = Image.new("RGBA", img.size, spec["bg"] + (255,))
    d = ImageDraw.Draw(out)
    lh = (h - 2 * pad) / len(spec["lines"])
    for i, ln in enumerate(spec["lines"]):
        x, y = pad, pad + i * lh + (lh - size) / 2 - size * 0.12
        for t, col in ln:
            d.text((x, y), t, font=f, fill=tuple(col) + (255,))
            x += f.getlength(t)
    return out


def pill(img, spec):
    """Banner lettering on a coloured pill (the win/lose/tie pills). The pill is rebuilt from its own silhouette: the colour
    at each depth from the edge is read off the left cap, which the lettering does not reach. What then differs from the
    rebuilt pill is the lettering (with its outline and shadow); its style is measured and the English text set."""
    w, h = img.size
    px = img.load()
    solid = img.getchannel("A").point(lambda v: 255 if v >= 250 else 0)
    x0, y0, x1, y1 = solid.getbbox()
    ymid = (y0 + y1) // 2
    prof = [px[x0 + k, ymid] for k in range(6)]  # the cap is clear of lettering this far in
    depth = Image.new("L", (w, h), 0)
    cur = solid
    for k in range(12):  # depth d = how many erosions a solid pixel survives
        depth = ImageChops.add(depth, cur.point(lambda v: 1 if v else 0))
        cur = erode(cur)
    out = img.copy()
    op = out.load()
    dp = depth.load()
    sp = solid.load()
    for y in range(h):
        for x in range(w):
            if sp[x, y]:
                op[x, y] = prof[min(dp[x, y] - 1, 5)]
    fake = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fp = fake.load()
    bx0, by0, bx1, by1 = spec["box"]
    for y in range(by0, by1):
        for x in range(bx0, bx1):
            if sp[x, y]:
                d = max(abs(px[x, y][i] - op[x, y][i]) for i in range(3))
                a = 255 if d >= 48 else (d * 255 // 48 if d > 6 else 0)
                if a:
                    fp[x, y] = px[x, y][:3] + (a,)
    st = style(fake)
    out.alpha_composite(render(st, spec["text"], spec.get("font", "humming"), spec.get("squeeze", 0.85), spec.get("bold")))
    return out


def shot(img, spec):
    """A screenshot in the manual: wipe each Japanese caption with its own row's background (taken from the pixel
    column `src`) and draw the English one over it, light or dark with an outline, centred in its box."""
    out = img.copy()
    px = out.load()
    dark0 = img.load()
    for it in spec["items"]:
        x0, y0, x1, y1 = it["erase"]
        for y in range(y0, y1):
            if it["src"] == "dark":  # text on a picture: only the dark pixels (and a 1 px halo) become the row's background
                lum = lambda c: (c[0] * 3 + c[1] * 6 + c[2]) // 10
                row = [px[x, y] for x in range(x0, x1)]
                lit = [c for c in row if lum(c) >= 200] or row
                c = tuple(sum(v[i] for v in lit) // len(lit) for i in range(4))
                for x in range(x0, x1):
                    if lum(dark0[x, y]) < 180 or any(lum(dark0[xx, yy]) < 160 for xx in (x - 1, x + 1) for yy in (y - 1, y, y + 1)):
                        px[x, y] = c
                continue
            if it["src"] == "row":  # no clean column: the brightest pixels of the row are its background
                row = [px[x, y] for x in range(x0, x1)]
                top = max(sum(c[:3]) for c in row)
                lit = [c for c in row if sum(c[:3]) >= top - 60]
                c = tuple(sum(v[i] for v in lit) // len(lit) for i in range(4))
            else:
                c = px[it["src"], y]
            for x in range(x0, x1):
                px[x, y] = c
        k = 8
        bx0, by0, bx1, by1 = it["box"]
        w, h = (bx1 - bx0) * k, (by1 - by0) * k
        font = ImageFont.truetype(FONTS[it.get("font", "humming_m")], 1)
        size = h
        while size > 4:
            font = ImageFont.truetype(FONTS[it.get("font", "humming_m")], size)
            l, t, r, b = font.getbbox(it["text"], stroke_width=it.get("stroke", 0) * k)
            if r - l <= w and b - t <= h:
                break
            size -= 2
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        stroke = it.get("stroke", 0) * k
        d.text((-l if it.get("align") == "left" else (w - (r - l)) // 2 - l, (h - (b - t)) // 2 - t), it["text"], font=font, fill=it["fill"] + (255,),
               stroke_width=stroke, stroke_fill=it.get("outline", (0, 0, 0)) + (255,))
        out.alpha_composite(lay.resize((bx1 - bx0, by1 - by0), Image.LANCZOS), (bx0, by0))
    return out


def build(files, names=None):
    os.makedirs(OUT, exist_ok=True)
    index = {}
    want = set(names or SPEC)
    seen = {}
    for rel in text.res_files(files):
        p = text.load(os.path.join(files, rel))
        for (n, t) in p.members:
            if t != "wimg" or n not in want:
                continue
            blob = p.get(n, t)
            key = hashlib.md5(blob).hexdigest()
            if (n, key) in seen:
                seen[(n, key)].append(rel)
                continue
            seen[(n, key)] = [rel]
            img, idx, pal = wimg.decode(blob)
            spec = SPEC[n]
            if spec.get("kind") == "glow":  # pale caption with a soft dark shadow (the sommelier logos)
                out = img.copy()
                out.paste((0, 0, 0, 0), spec.get("clear", spec["box"]))
                cov = thin_cov(img.size, spec["box"], spec["text"], spec.get("track", 0.05), spec.get("font"))
                sh = ImageChops.offset(cov.filter(ImageFilter.GaussianBlur(1.5)), 2, 2).point(lambda v: int(v * 0.6))
                shl = Image.new("RGBA", img.size, (10, 10, 0, 255))
                shl.putalpha(sh)
                out.alpha_composite(shl)
                top, bot = spec["colors"]
                fill = Image.new("RGBA", img.size)
                fy0, fy1 = spec["box"][1], spec["box"][3]
                for y in range(img.height):
                    t = min(max((y - fy0) / max(1, fy1 - fy0), 0), 1)
                    c = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
                    fill.paste(c + (255,), (0, y, img.width, y + 1))
                fill.putalpha(cov)
                out.alpha_composite(fill)
                nidx, npal = wimg.quantize(out, len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                if os.path.isdir(os.path.join(OUT, "preview")):
                    out.save(os.path.join(OUT, "preview", fn.replace(".wimg", ".png")))
                print(fn, spec["text"])
                continue
            if spec.get("kind") == "lines":
                out = lines(img, spec)
                nidx, npal = wimg.quantize(out, len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                if os.path.isdir(os.path.join(OUT, "preview")):
                    out.save(os.path.join(OUT, "preview", fn.replace(".wimg", ".png")))
                print(fn, "lines")
                continue
            if spec.get("kind") == "pill":
                out = pill(img, spec)
                nidx, npal = wimg.quantize(out, len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                if os.path.isdir(os.path.join(OUT, "preview")):
                    out.save(os.path.join(OUT, "preview", fn.replace(".wimg", ".png")))
                print(fn, spec["text"])
                continue
            if spec.get("kind") == "shot":
                out = shot(img, spec)
                nidx, npal = wimg.quantize(out, len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                if os.path.isdir(os.path.join(OUT, "preview")):
                    out.save(os.path.join(OUT, "preview", fn.replace(".wimg", ".png")))
                print(fn, "shot")
                continue
            if spec.get("kind") == "blank":  # a word with no English counterpart: fully transparent
                nidx, npal = wimg.quantize(Image.new("RGBA", img.size, (0, 0, 0, 0)), len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                print(fn, "blank")
                continue
            if spec.get("kind") == "compose":
                if "shadow_of" in spec:
                    src = SPEC[spec["shadow_of"]]
                    base = wimg.decode(p.get(spec["shadow_of"], "wimg"))[0]
                    out = shadow(compose(base, src))
                else:
                    out = compose(img, spec)
                nidx, npal = wimg.quantize(out, len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                if os.path.isdir(os.path.join(OUT, "preview")):
                    out.save(os.path.join(OUT, "preview", fn.replace(".wimg", ".png")))
                print(fn, "compose")
                continue
            if spec.get("kind") == "plate":
                out = plate(img, spec)
                nidx, npal = wimg.quantize(out, len(pal))
                fn = f"{n}-{key[:6]}.wimg"
                open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
                print(fn, spec["text"])
                continue
            if not img.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox():
                print("skip (no opaque pixels)", n, rel)
                continue
            st = style(img)
            out = render(st, spec["text"], spec.get("font", "humming"), spec.get("squeeze", 0.85), spec.get("bold"))
            nidx, npal = wimg.quantize(out, len(pal))
            fn = f"{n}-{key[:6]}.wimg"
            open(os.path.join(OUT, fn), "wb").write(wimg.encode(blob, nidx, npal))
            out.save(os.path.join(OUT, "preview", fn.replace(".wimg", ".png"))) if os.path.isdir(os.path.join(OUT, "preview")) else None
            print(fn, spec["text"], "W", st["W"])
    for (n, key), rels in seen.items():
        index[f"{n}-{key[:6]}"] = dict(name=n, orig=key, archives=rels)
    json.dump(index, open(os.path.join(OUT, "index.json"), "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2:] or None)
