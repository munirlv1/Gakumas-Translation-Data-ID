#!/usr/bin/env python3
"""Extract + glossary-apply semua chunk untuk file-file yang diberi, lalu laporkan sisa."""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import gt

def slug(rel, skip):
    return re.sub(r'[^a-zA-Z0-9]+', '_', rel).strip('_') + '_%06d' % skip

def main():
    out = {}
    for rel in sys.argv[1:]:
        items = gt.collect(rel)
        if isinstance(items, tuple):
            items = items[1]
        skip = 0
        while skip < len(items):
            s = slug(rel, skip)
            subprocess.run([sys.executable, os.path.join(ROOT, 'scripts/gt.py'), 'extract',
                            '--file', rel, '--skip', str(skip), '--size', '5000'],
                           check=True, capture_output=True)
            subprocess.run([sys.executable, os.path.join(ROOT, 'scripts/glossary.py'), 'apply', s],
                           check=True, capture_output=True)
            b = json.load(open(os.path.join(ROOT, 'work', s, 'batch_in.json')))
            o = json.load(open(os.path.join(ROOT, 'work', s, 'batch_out.json')))
            left = sorted({v for k, v in b.items() if v == o[k] and v.strip()})
            out[s] = left
            print(s, 'items', len(b), 'leftover', len(left))
            skip += 5000
    json.dump(out, open(os.path.join(ROOT, 'work/leftovers.json'), 'w'), ensure_ascii=False, indent=1)

main()
