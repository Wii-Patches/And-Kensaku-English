"""And-Kensaku "Pres" resource archives (the decompressed .res files).

Layout (little-endian):
  0x00 "Pres" | 0x04 0x20 | 0x08 group count (7) | 0x0C checksum (see checksum())
  0x20 group count x (table offset, entry count)
  each entry, 0x20 bytes: data offset, data size, name offset, name part count, 16 zero bytes
  a name is name-part-count u32 pointers to NUL-terminated strings: (name, type, "")
Members are edited in place: a new blob that fits the old slot overwrites it, a larger one is appended
(0x20-aligned) after the last byte in use, inside the file's zero padding when there is room.

    p = Pres(data); p.set("ID901_title_text", "tr2", blob); out = p.build()
"""
import struct


class Pres:
    def __init__(self, data):
        assert data[:4] == b"Pres", "not a Pres archive"
        self.data = bytearray(data)
        u = lambda o: struct.unpack_from("<I", data, o)[0]
        self.members = {}  # (name, type) -> entry offset
        for g in range(u(8)):
            table, count = struct.unpack_from("<2I", data, 0x20 + 8 * g)
            for k in range(count):
                e = table + 0x20 * k
                no, ne = struct.unpack_from("<2I", data, e + 8)
                parts = [data[u(no + 4 * j):data.index(b"\0", u(no + 4 * j))].decode("latin-1") for j in range(ne)]
                if len(parts) >= 2:
                    self.members.setdefault((parts[0], parts[1]), e)
        self.end = len(bytes(self.data).rstrip(b"\0"))

    def get(self, name, type):
        off, size = struct.unpack_from("<2I", self.data, self.members[(name, type)])
        return bytes(self.data[off:off + size])

    def set(self, name, type, blob):
        e = self.members[(name, type)]
        off, size = struct.unpack_from("<2I", self.data, e)
        if len(blob) > size:
            off = self.end = (self.end + 0x1F) & ~0x1F
            self.end += len(blob)
            if self.end > len(self.data):
                self.data += bytes(((self.end + 0x1F) & ~0x1F) - len(self.data))
        else:
            self.data[off + len(blob):off + size] = bytes(size - len(blob))
        self.data[off:off + len(blob)] = blob
        struct.pack_into("<2I", self.data, e, off, len(blob))

    def build(self):
        out = bytearray(self.data)
        c = checksum(out)
        out[0x0C:0x10] = bytes([(out[0x0C] & 3) | (c << 2 & 0xFF), c >> 6 & 0xFF, c >> 14 & 0xFF, c >> 22 & 0xFF])
        return bytes(out)


def checksum(data):
    """The 30-bit checksum the game verifies on load (main.dol 0x800f6878): bytes 0x0C-0x0F hold it in
    their top 30 bits, with 2 flag bits below; with those 30 bits zeroed, h = (h ^ b) + b over every byte."""
    b = bytearray(data)
    b[0x0C] &= 3
    b[0x0D:0x10] = bytes(3)
    h = 0
    for x in b:
        h = ((h ^ x) + x) & 0xFFFFFFFF
    return h & 0x3FFFFFFF
