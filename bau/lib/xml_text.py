"""Convert packed BigWorld XML (packed_xml.Node) to the plain-text XML format the
game also accepts, and parse that text format back into Nodes."""
import base64, re
import packed_xml

def fmt_value(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float):
        return '%f' % v
    if isinstance(v, tuple):
        return ' '.join('%f' % x for x in v)
    if isinstance(v, bytes):
        return base64.b64encode(v).decode('ascii')
    return str(v)

def to_text(node, root_name, indent=''):
    out = []
    def emit(n, ind):
        val = fmt_value(n.value)
        if not n.children:
            out.append('%s<%s>\t%s\t</%s>' % (ind, n.name, val, n.name))
        else:
            out.append('%s<%s>%s' % (ind, n.name, ('\t' + val + '\t') if val else ''))
            for c in n.children:
                emit(c, ind + '  ')
            out.append('%s</%s>' % (ind, n.name))
    out.append('<%s>' % root_name)
    for c in node.children:
        emit(c, '  ')
    out.append('</%s>' % root_name)
    return '\n'.join(out) + '\n'

_tok = re.compile(r'<(/?)([^<>/\s]+)\s*>|([^<]+)')

def parse_text(text):
    root = packed_xml.Node('root')
    stack = [root]; first = True
    for m in _tok.finditer(text):
        close, name, data = m.groups()
        if name:
            if first and not close:
                first = False; stack[0].name = name; continue
            if close:
                if len(stack) > 1:
                    n = stack.pop()
                    if isinstance(n.value, list): n.value = ''.join(n.value).strip()
                continue
            n = packed_xml.Node(name); n.value = []
            stack[-1].children.append(n); stack.append(n)
        elif data is not None and len(stack) > 1:
            if isinstance(stack[-1].value, list): stack[-1].value.append(data)
    return root
