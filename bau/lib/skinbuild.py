"""Build a Skinner-compatible skin folder for one vehicle.

Usage idea: build_skin(src_dir, out_root, nation, folder, texture_fn)
- src_dir: extracted original vehicle folder (vehicles/<nation>/<folder>)
- texture_fn(name, PIL.Image RGBA) -> PIL.Image RGBA for hull/turret AM textures
Writes res/vehicles/tv.protanki.skinner/<nation>/<folder>/... under out_root.
"""
import io, os, re, struct, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import packed_xml, xml_text

SK = 'vehicles/tv.protanki.skinner'

def dds_dxt1_with_mips(img):
    img = img.convert('RGBA')
    w, h = img.size
    levels = []
    cur = img
    while True:
        b = io.BytesIO(); cur.save(b, format='DDS', pixel_format='DXT1')
        data = b.getvalue()
        hdr_size = 128 + (20 if data[84:88] == b'DX10' else 0)
        levels.append(data[hdr_size:])
        if cur.size == (1, 1):
            break
        nw, nh = max(1, cur.size[0] // 2), max(1, cur.size[1] // 2)
        cur = cur.resize((nw, nh), Image.LANCZOS)
    hdr = bytearray(128)
    hdr[0:4] = b'DDS '
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000
    struct.pack_into('<IIIIIII', hdr, 4, 124, flags, h, w, len(levels[0]), 0, len(levels))
    struct.pack_into('<II4s', hdr, 76, 32, 0x4, b'DXT1')          # pixel format
    struct.pack_into('<I', hdr, 108, 0x1000 | 0x400000 | 0x8)        # caps: texture|mipmap|complex
    return bytes(hdr) + b''.join(levels)

def flat_transform_fix(node):
    """packed transforms are 12-float tuples; text format wants row0..row3."""
    for c in node.children:
        if c.name == 'transform' and isinstance(c.value, tuple) and len(c.value) == 12:
            v = c.value; c.value = None
            rows = []
            for i in range(4):
                r = packed_xml.Node('row%d' % i); r.value = ' '.join('%f' % x for x in v[i*3:i*3+3]); rows.append(r)
            c.children = rows + c.children
        flat_transform_fix(c)

def walk(n):
    yield n
    for c in n.children:
        yield from walk(c)

def build_skin(src_dir, out_root, nation, folder, texture_fn, skin_textures_re=r'_(hull|turret)_\d+_am\.dds$'):
    orig_prefix = 'vehicles/%s/%s/' % (nation, folder)
    skin_prefix = '%s/%s/%s/' % (SK, nation, folder)
    dst = os.path.join(out_root, 'res', skin_prefix)
    os.makedirs(os.path.join(dst, 'normal', 'lod0'), exist_ok=True)
    replaced = {}
    # textures
    for fn in os.listdir(src_dir):
        if re.search(skin_textures_re, fn, re.I):
            im = Image.open(os.path.join(src_dir, fn)).convert('RGBA')
            out = texture_fn(fn, im)
            open(os.path.join(dst, fn), 'wb').write(dds_dxt1_with_mips(out))
            replaced[(orig_prefix + fn).lower()] = skin_prefix + fn
    written = []
    # alle Detailstufen (lod0 = nah ... lod4 = sehr weit). Ohne lod1+ zeigt das Spiel den Skin nur aus der Naehe.
    lods = sorted(d for d in os.listdir(os.path.join(src_dir, 'normal')) if re.match(r'^lod\d+$', d))
    for lod in lods:
        ldir = os.path.join(src_dir, 'normal', lod)
        os.makedirs(os.path.join(dst, 'normal', lod), exist_ok=True)
        for fn in sorted(os.listdir(ldir)):
            base, ext = os.path.splitext(fn)
            path = os.path.join(ldir, fn)
            if ext == '.model':
                r = packed_xml.parse(open(path, 'rb').read())
                for n in r.children:
                    if n.name in ('nodefullVisual', 'parent') and isinstance(n.value, str):
                        n.value = n.value.strip().replace(orig_prefix, skin_prefix)
                txt = xml_text.to_text(r, fn.lower())
            elif ext == '.visual_processed':
                r = packed_xml.parse(open(path, 'rb').read())
                flat_transform_fix(r)
                if r.find('primitivesName') is None:
                    p = packed_xml.Node('primitivesName'); p.value = orig_prefix + 'normal/%s/' % lod + base
                    r.children.insert(0, p)
                for n in walk(r):
                    if n.name == 'Texture' and isinstance(n.value, str):
                        key = n.value.strip().lower()
                        if key in replaced:
                            n.value = replaced[key]
                txt = xml_text.to_text(r, fn.lower())
            else:
                continue
            open(os.path.join(dst, 'normal', lod, fn), 'w', newline='\n').write(txt)
            written.append(lod + '/' + fn)
    return dst, sorted(replaced.values()), written
