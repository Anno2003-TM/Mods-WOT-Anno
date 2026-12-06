import struct
def varint(b, p):
    r = 0; s = 0
    while True:
        c = b[p]; p += 1; r |= (c & 0x7f) << s; s += 7
        if c < 0x80: return r, p
def fields(b, p=0, end=None):
    end = len(b) if end is None else end
    while p < end:
        key, p = varint(b, p); fn, wt = key >> 3, key & 7
        if wt == 0: v, p = varint(b, p); yield fn, 0, v
        elif wt == 1: yield fn, 1, b[p:p+8]; p += 8
        elif wt == 2:
            ln, p = varint(b, p); yield fn, 2, b[p:p+ln]; p += ln
        elif wt == 5: yield fn, 5, b[p:p+4]; p += 4
        else: raise ValueError('wiretype %d at %d' % (wt, p))
def is_msg(b):
    try:
        n = 0
        for f in fields(b): n += 1
        return n > 0
    except Exception: return False
def summary(b, depth=0, maxd=4, path=''):
    import collections
    stats = collections.OrderedDict()
    for fn, wt, v in fields(b):
        k = (fn, wt); st = stats.setdefault(k, [0, None]); st[0] += 1
        if st[1] is None: st[1] = v
    for (fn, wt), (cnt, ex) in stats.items():
        tag = '%s%s.%d' % ('  '*depth, path, fn)
        if wt == 2:
            if depth < maxd and is_msg(ex):
                print('%s msg x%d (len %d)' % (tag, cnt, len(ex))); summary(ex, depth+1, maxd, path+'.%d' % fn)
            else:
                print('%s bytes x%d len %d %r' % (tag, cnt, len(ex), ex[:24]))
        elif wt == 5: print('%s f32 x%d %s' % (tag, cnt, struct.unpack('<f', ex)[0]))
        elif wt == 1: print('%s f64 x%d %s' % (tag, cnt, struct.unpack('<d', ex)[0]))
        else: print('%s varint x%d %d' % (tag, cnt, ex))
