#!/usr/bin/env python3
"""Verify translated coverage of resource/*.txt outputs vs sources (skips name-only spans)."""
import os, sys
sys.path.insert(0, os.path.expanduser('~/gakumas-id/scripts'))
import gt

def items(rel, root):
    lines = open(os.path.join(root, rel), encoding='utf-8').read().splitlines(True)
    names = gt.names_set()
    out = {}
    for i, line in enumerate(lines):
        for (s, e, key) in gt.txt_spans(line):
            val = line[s:e]
            if not gt.HAS_LETTER.search(val):
                continue
            core = val.strip(' .!?~ー―…\u3002\uff01\uff1f♪♡')
            if val in names or gt.NAME_RE.match(val) or core in names or gt.NAME_RE.match(core):
                continue
            out[(i, key)] = val
    return out

def check(rel, root=None):
    root = root or gt.SRC
    a = items(rel, root)
    b = items(rel, gt.OUT)
    if not b:
        return None
    same = sum(1 for k, v in a.items() if b.get(k) == v)
    return (len(a), same)

if __name__ == '__main__':
    names = sys.argv[1:]
    if not names:
        d = os.path.join(gt.OUT, 'resource')
        names = sorted(n for n in os.listdir(d) if n.endswith('.txt')) if os.path.isdir(d) else []
    tt = td = 0
    bad = []
    for n in names:
        r = check('resource/' + n)
        if r is None:
            bad.append((n, 'missing')); continue
        tt += r[0]; td += r[1]
        if r[1]:
            bad.append((n, r[1], r[0]))
    print('files %d  spans %d  untranslated %d' % (len(names), tt, td))
    for x in bad[:40]:
        print('  ', x)
