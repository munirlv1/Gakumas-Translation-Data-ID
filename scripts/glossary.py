#!/usr/bin/env python3
"""Build/apply an EN->ID glossary for masterTrans batches.

  python3 scripts/glossary.py seed          # kumpulkan pasangan dari file yang sudah selesai
  python3 scripts/glossary.py apply <slug>  # isi batch_out.json dari glossary, laporkan sisa
"""
import json, os, sys, glob, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/home/ubuntu/gakumas-en/local-files'
DST = os.path.join(ROOT, 'local-files')
GLOSS = os.path.join(ROOT, 'work', 'glossary.json')

def load():
    if os.path.exists(GLOSS):
        return json.load(open(GLOSS))
    return {}

def save(g):
    json.dump(g, open(GLOSS, 'w'), ensure_ascii=False, indent=1, sort_keys=True)

def seed():
    g = load()
    added = 0
    for p in glob.glob(os.path.join(DST, '**', '*.json'), recursive=True):
        rel = os.path.relpath(p, DST)
        s = os.path.join(SRC, rel)
        if not os.path.exists(s):
            continue
        try:
            a = json.load(open(s)); b = json.load(open(p))
        except Exception:
            continue
        for k, v in b.items():
            if k in a and isinstance(v, str) and isinstance(a[k], str) and v != a[k]:
                if len(v) <= 300 and v not in g:
                    g[a[k]] = v
                    added += 1
    save(g)
    print('glossary entries:', len(g), 'new:', added)

PROSE = re.compile(r'[A-Za-z]{3,}.*[a-z]|\s')

def apply(slug):
    g = load()
    d = os.path.join(ROOT, 'work', slug) + '/'
    b = json.load(open(d + 'batch_in.json'))
    out, left = {}, []
    for k, v in b.items():
        if v in g:
            out[k] = g[v]
        elif v.strip() in g:
            core = g[v.strip()]
            lead = v[:len(v)-len(v.lstrip())]
            trail = v[len(v.rstrip()):]
            out[k] = lead + core + trail
        else:
            out[k] = v
            if ' ' in v.strip() and re.search(r'[A-Za-z]{3}', v) and not re.fullmatch(r'[A-Za-z0-9_\-#\.\(\)\/]*', v.strip()):
                left.append(v)
    json.dump(out, open(d + 'batch_out.json', 'w'), ensure_ascii=False, indent=1)
    uniq = sorted(set(left))
    print('slug', slug, 'items', len(b), 'leftover', len(uniq))
    for v in uniq[:40]:
        print('  -', v[:150])

if __name__ == '__main__':
    if sys.argv[1] == 'seed':
        seed()
    else:
        apply(sys.argv[2])
