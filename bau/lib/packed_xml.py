"""Decoder for BigWorld/WoT packed XML -> nested dicts (name -> list of nodes)."""
import struct

MAGIC = 0x62A14E45

class Node:
    __slots__ = ('name', 'value', 'children')
    def __init__(self, name):
        self.name = name; self.value = None; self.children = []
    def find(self, name):
        for c in self.children:
            if c.name == name:
                return c
        return None
    def text(self, name, default=None):
        c = self.find(name)
        return default if c is None else c.value

def _read_data(buf, typ, start, end, d):
    raw = buf[start:end]
    n = end - start
    if typ == 1:
        return raw.decode('utf-8', 'replace')
    if typ == 2:
        if n == 0: return 0
        fmt = {1: '<b', 2: '<h', 4: '<i', 8: '<q'}[n]
        return struct.unpack(fmt, raw)[0]
    if typ == 3:
        cnt = n // 4
        v = struct.unpack('<%df' % cnt, raw)
        return v[0] if cnt == 1 else v
    if typ == 4:
        return n == 1 and raw[0] == 1
    if typ == 5:
        return raw
    return raw

def _read_element(buf, pos, d, node):
    count = struct.unpack_from('<h', buf, pos)[0]; pos += 2
    self_desc = struct.unpack_from('<i', buf, pos)[0]; pos += 4
    kids = []
    for _ in range(count):
        ni, desc = struct.unpack_from('<hi', buf, pos); pos += 6
        kids.append((ni, desc))
    base = pos
    s_type = (self_desc >> 28) & 0xF; s_end = self_desc & 0x0FFFFFFF
    node.value = _read_data(buf, s_type, base, base + s_end, d) if s_type != 0 else None
    prev = s_end
    for ni, desc in kids:
        typ = (desc >> 28) & 0xF; end = desc & 0x0FFFFFFF
        child = Node(d[ni])
        if typ == 0:
            _read_element(buf, base + prev, d, child)
        else:
            child.value = _read_data(buf, typ, base + prev, base + end, d)
        node.children.append(child)
        prev = end
    return base + prev

def parse(buf):
    if struct.unpack_from('<I', buf, 0)[0] != MAGIC:
        raise ValueError('not packed xml')
    pos = 5
    d = []
    while True:
        e = buf.index(b'\x00', pos)
        s = buf[pos:e].decode('utf-8', 'replace'); pos = e + 1
        if not s:
            break
        d.append(s)
    root = Node('root')
    _read_element(buf, pos, d, root)
    return root
