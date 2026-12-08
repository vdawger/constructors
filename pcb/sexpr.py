"""Tiny S-expression reader/writer for KiCad files."""
import re
class Sym(str):
    pass
_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)
def parse(text):
    stack, cur, pos = [], [], 0
    while True:
        m = _tok.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur); cur = []
        elif m.group(2):
            done = cur; cur = stack.pop(); cur.append(done)
        elif m.group(3) is not None:
            cur.append(m.group(3).replace('\\"', '"').replace('\\\\', '\\'))
        else:
            cur.append(Sym(m.group(4)))
    return cur[0]
def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
def dump(e, ind=0):
    if isinstance(e, list):
        simple = all(not isinstance(x, list) for x in e)
        if simple:
            return "(" + " ".join(dump(x) for x in e) + ")"
        out = "(" + " ".join(dump(x) for x in e if not isinstance(x, list))
        for x in e:
            if isinstance(x, list):
                out += "\n" + "\t" * (ind + 1) + dump(x, ind + 1)
        return out + "\n" + "\t" * ind + ")"
    if isinstance(e, Sym):
        return str(e)
    if isinstance(e, bool):
        return "yes" if e else "no"
    if isinstance(e, (int, float)):
        s = ("%.4f" % e).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return q(e)
def find(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
def find1(e, key):
    r = find(e, key); return r[0] if r else None
