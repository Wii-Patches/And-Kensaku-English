"""And-Kensaku "WIMG" textures (big-endian header, GX tiling): decode to RGBA, re-encode with a new palette.

Header: "WIMG", 0x04 0x20, 0x08 u16 width, u16 height, 0x0C u8 format, 0x0D 3, 0x0E 1, 0x10 u32 pixel offset (0x20),
0x14 u32 palette offset. Formats: 1 = CI4 (8x8 tiles), 2 = CI8 (8x4 tiles), 9 = RGBA32 (4x4 tiles, no palette).

The palette is NOT RGBA8888 entries. It is two planes of 16-bit pairs, one pair per index, n entries each (n = 16 or 256):
plane 1 is (G, R), plane 2 is (A, B). Reading it as RGBA8888 gives garbage colours (green/purple fringes) and a
wrong alpha ramp on anti-aliased text.
"""
import struct

from PIL import Image

TILE = {1: (8, 8, 16), 2: (8, 4, 256)}  # format -> (tile width, tile height, palette size)


def header(b):
    w, h = struct.unpack_from(">2H", b, 8)
    return w, h, b[0x0C], struct.unpack_from(">2I", b, 0x10)


def decode(b):
    """-> (RGBA image, indices[h][w] or None, palette[(r,g,b,a)] or None)"""
    w, h, fmt, (off, poff) = header(b)
    img = Image.new("RGBA", (w, h))
    px = img.load()
    if fmt == 9:
        p = off
        for ty in range(0, h, 4):
            for tx in range(0, w, 4):
                for k in range(16):
                    a, r, g, bb = b[p + 2 * k], b[p + 2 * k + 1], b[p + 32 + 2 * k], b[p + 33 + 2 * k]
                    px[tx + k % 4, ty + k // 4] = (r, g, bb, a)
                p += 64
        return img, None, None
    tw, th, n = TILE[fmt]
    pal = [(b[poff + 2 * i + 1], b[poff + 2 * i], b[poff + 2 * n + 2 * i + 1], b[poff + 2 * n + 2 * i]) for i in range(n)]
    idx = [[0] * w for _ in range(h)]
    p = 0
    for ty in range(0, h, th):
        for tx in range(0, w, tw):
            for j in range(th):
                for i in range(tw):
                    v = b[off + p] if fmt == 2 else (b[off + (p >> 1)] >> (4 if p % 2 == 0 else 0)) & 15
                    p += 1
                    idx[ty + j][tx + i] = v
                    px[tx + i, ty + j] = pal[v]
    return img, idx, pal


def encode(template, idx, pal):
    """A WIMG the size of `template` (same header and layout) holding indices idx[h][w] and palette pal."""
    w, h, fmt, (off, poff) = header(template)
    tw, th, n = TILE[fmt]
    assert len(pal) <= n
    pal = list(pal) + [(0, 0, 0, 0)] * (n - len(pal))
    out = bytearray(template)
    pix = bytearray()
    for ty in range(0, h, th):
        for tx in range(0, w, tw):
            for j in range(th):
                for i in range(tw):
                    pix.append(idx[ty + j][tx + i])
    if fmt == 1:
        pix = bytearray((pix[i] << 4) | pix[i + 1] for i in range(0, len(pix), 2))
    out[off:off + len(pix)] = pix
    for i, (r, g, b, a) in enumerate(pal):
        out[poff + 2 * i:poff + 2 * i + 2] = bytes((g, r))
        out[poff + 2 * n + 2 * i:poff + 2 * n + 2 * i + 2] = bytes((a, b))
    return bytes(out)


def quantize(rgba, colors):
    """RGBA image -> (indices[h][w], palette) with at most `colors` entries; index 0 is fully transparent."""
    q = rgba.quantize(colors=colors, method=Image.Quantize.LIBIMAGEQUANT, dither=Image.Dither.NONE)
    flat = q.getpalette("RGBA")
    pal = [tuple(flat[4 * i:4 * i + 4]) for i in range(len(flat) // 4)]
    pal += [(0, 0, 0, 0)] * (colors - len(pal))
    w, h = rgba.size
    qp = q.load()
    used = {qp[x, y] for y in range(h) for x in range(w)}
    # move a fully transparent entry to index 0 (the originals keep their clear colour there)
    clear = next((i for i in sorted(used) if pal[i][3] == 0), None)
    order = list(range(colors))
    if clear is not None and clear != 0:
        order[0], order[clear] = order[clear], order[0]
    remap = {old: new for new, old in enumerate(order)}
    idx = [[remap[qp[x, y]] for x in range(w)] for y in range(h)]
    return idx, [pal[o] for o in order]
