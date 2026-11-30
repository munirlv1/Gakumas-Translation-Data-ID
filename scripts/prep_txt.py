#!/usr/bin/env python3
"""Prep batch for txt files: extract chunks + glossary apply, print leftovers."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.expanduser('~/gakumas-id/scripts'))
ROOT = os.path.expanduser('~/gakumas-id')
os.chdir(ROOT)
import gt

def slugs_for(rel):
    return sorted(d for d in os.listdir('work') if d.startswith(gt.slugify(rel)))

def prep(rel, size=0):
    # remove old chunks
    for d in slugs_for(rel):
        for f in os.listdir('work/'+d):
            os.remove('work/%s/%s' % (d, f))
        os.rmdir('work/'+d)
    gt.cmd_extract(type('A', (), {'file': rel, 'skip': 0, 'size': size or 10**9, 'limit': 0, 'skip_names': True}))
    out = []
    for d in slugs_for(rel):
        subprocess.run(['python3','scripts/glossary.py','apply',d],capture_output=True)
        bi = json.load(open('work/%s/batch_in.json' % d))
        bo = json.load(open('work/%s/batch_out.json' % d))
        for k, v in bo.items():
            if v == bi[k]:
                out.append((d, k, bi[k]))
    return out

if __name__ == '__main__':
    files = sys.argv[1:]
    tot = 0
    for rel in files:
        left = prep('resource/' + rel)
        tot += len(left)
        print('##', rel, 'untranslated', len(left))
        for d, k, v in left:
            print('%s\t%s\t%s' % (rel, k, v))
    print('TOTAL', tot)
