#!/usr/bin/env python3
"""Tandai string yang belum diterjemahkan (nilai masih sama dengan sumber)."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = re.compile(r'^[A-Za-z0-9_\-\.#/:+%×～〜 ・()\[\]]*$')

def suspect(v):
    s = v.strip()
    if not s or not re.search(r'[A-Za-z]', s):
        return False
    if len(s.split()) == 1:
        return False          # 1 kata: id/nama/label
    if s.isupper():
        return False
    return True

def main():
    out = {}
    for slug in sys.argv[1:]:
        b = json.load(open(os.path.join(ROOT, 'work', slug, 'batch_in.json')))
        o = json.load(open(os.path.join(ROOT, 'work', slug, 'batch_out.json')))
        sus = sorted({v for k, v in b.items() if v == o[k] and suspect(v)})
        out[slug] = sus
        print(slug, 'suspect', len(sus))
        for s in sus[:int(os.environ.get('SHOW', '0'))]:
            print('   ', repr(s[:120]))
    json.dump(out, open(os.path.join(ROOT, 'work/suspects.json'), 'w'), ensure_ascii=False, indent=1)

main()
