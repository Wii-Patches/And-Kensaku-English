"""And-Kensaku .tr2 tables (the text tables inside .res files, and the upd/ files): read, edit and rebuild.

Layout (all little-endian), after TylerJaacks/AndKensakuResearch docs/TR2.md:
  file:    ".tr2" | version | name | ... | table_off @0x38 | count @0x3C | count x (index, offset, 0x14, size, size)
  section: 0x80-byte header (name @0, "jajp"/"yobi8" tags, type @0x40, sizes @0x74, entry count @0x7C)
           | count x (id, value offset, value length) | values packed in order, text ones NUL-terminated
The header bytes 0x30-0x7B are kept as they are. Untouched sections keep their offsets, so an unedited file
rebuilds byte for byte; a section that grows moves the ones after it (each starts on a 0x10 boundary).

    t = Tr2(open("Puzzle.tr2", "rb").read())
    s = t["901_TITLE_TEXT"]; s.entries[0][1] = "Title"; out = t.build()
"""
import struct

TEXT = {"UTF-8": ("utf-8", 1), "UTF-16LE": ("utf-16-le", 2), "FLOAT": ("ascii", 1), "INT": ("ascii", 1), "ASCII": ("latin-1", 1)}
NUM = {"INT8": "b", "UINT8": "B", "INT16": "h", "UINT16": "H", "INT32": "i", "UINT32": "I", "FLOAT32": "f"}


def _end16(b, o):
    """End of a UTF-16LE string starting at o (first aligned NUL pair)."""
    while b[o:o + 2] != b"\0\0":
        o += 2
    return o


class _Values(dict):
    def __init__(self, section):
        super().__init__((vid, v) for vid, v in reversed(section.entries))
        self._entries = section.entries

    def __setitem__(self, vid, v):
        next(e for e in self._entries if e[0] == vid)[1] = v
        super().__setitem__(vid, v)


class Section:
    def __init__(self, blob):
        self.header = bytearray(blob[:0x80])
        self.name = blob[:0x30].split(b"\0")[0].decode("ascii")
        self.type = blob[0x40:0x50].split(b"\0")[0].decode("ascii")
        count = struct.unpack_from("<I", blob, 0x7C)[0]
        # [id, value] in table order; ids can repeat. A value is a str (text types; a list of str for arrays)
        # or a list of numbers (numeric types; one cell may hold several).
        self.entries = []
        for k in range(count):
            vid, off, n = struct.unpack_from("<3I", blob, 0x80 + 12 * k)
            self.entries.append([vid, self._decode(blob[off:off + n])])
        self.raw = bytes(blob)  # what build() returns while the section is unchanged
        self._snap = repr(self.entries)

    @property
    def values(self):
        """id -> value of the first entry with that id; assigning sets that entry."""
        return _Values(self)

    def _decode(self, b):
        if self.type in TEXT:
            enc, term = TEXT[self.type]
            if b[:2] == b"\xff\xff":  # array: FFFF, byte offset of each element, FFFF, NUL-terminated elements
                n = (struct.unpack_from("<H", b, 2)[0] - 4) // 2
                offs = struct.unpack_from(f"<{n}H", b, 2)
                b += bytes(term)  # the stored length leaves out the last terminator
                return [b[o:b.index(bytes(term), o) if term == 1 else _end16(b, o)].decode(enc) for o in offs]
            return b.decode(enc)
        fmt = NUM[self.type]
        return list(struct.unpack(f"<{len(b) // struct.calcsize(fmt)}{fmt}", b))

    def _encode(self, v):
        if self.type in TEXT:
            enc, term = TEXT[self.type]
            if isinstance(v, list):
                parts = [x.encode(enc) + bytes(term) for x in v]
                offs, at = [], 4 + 2 * len(v)
                for part in parts:
                    offs.append(at)
                    at += len(part)
                b = b"\xff\xff" + struct.pack(f"<{len(v)}H", *offs) + b"\xff\xff" + b"".join(parts)
                return b[:-term], b
            b = v.encode(enc)
            return b, b + bytes(term)
        b = struct.pack(f"<{len(v)}{NUM[self.type]}", *v)
        return b, b

    def build(self):
        if repr(self.entries) == self._snap:
            return self.raw
        index, pool = bytearray(), bytearray()
        start = 0x80 + 12 * len(self.entries)
        for vid, v in self.entries:
            value, stored = self._encode(v)
            index += struct.pack("<3I", vid, start + len(pool), len(value))
            pool += stored
        header = self.header
        header[0x7C:0x80] = struct.pack("<I", len(self.entries))
        out = bytes(header + index + pool)
        return out + bytes(-len(out) % 0x10)


class Tr2:
    def __init__(self, data):
        self.data = bytes(data)
        table, count = struct.unpack_from("<II", data, 0x38)
        self.entries = [struct.unpack_from("<5I", data, table + 0x14 * i) for i in range(count)]
        self.sections = [Section(data[off:off + size]) for _, off, _, size, _ in self.entries]

    def __getitem__(self, name):
        return next(s for s in self.sections if s.name == name)

    def build(self, size=None):
        """The rebuilt file, zero-padded to size (default: the original file's size, or what it grew to)."""
        table, count = struct.unpack_from("<II", self.data, 0x38)
        out = bytearray(self.data[:table + 0x14 * count])
        moved = False
        for i, (s, (idx, off, hs, _, _)) in enumerate(zip(self.sections, self.entries)):
            blob = s.build()
            if blob is s.raw and not moved and off >= len(out):  # untouched and still where it was: keep its offset (and any gap)
                at = off
            else:
                at = len(out) + (-len(out) % 0x10)
                moved = moved or at != off
            out += bytes(at - len(out)) + blob
            struct.pack_into("<5I", out, table + 0x14 * i, idx, at, hs, len(blob), len(blob))
        size = max(len(self.data), len(out) + (-len(out) % 0x10)) if size is None else size
        assert len(out) <= size, f"{len(out):#x} bytes do not fit in {size:#x}"
        return bytes(out) + bytes(size - len(out))
