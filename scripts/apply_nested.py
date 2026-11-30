#!/usr/bin/env python3
"""Terapkan work/nested_map.json ke field bersarang masterTrans lewat gt.py merge."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.expanduser('~/gakumas-id/scripts'))
import gt

MAP = os.path.join(gt.WORK, 'nested_map.json')


def lookup(val, map_):
    """Terjemahan satu nilai: exact, tanpa spasi/newline akhir, atau gabungan baris."""
    if val in map_:
        return map_[val]
    core = val.rstrip(' \n')
    suffix = val[len(core):]
    if core != val and core and core in map_:
        return map_[core] + suffix
    if '\n' in val:
        parts = val.split('\n')
        done = []
        hit = 0
        for p in parts:
            t = lookup(p, map_) if p.strip() else p
            if t is None:
                t = p
            elif t != p:
                hit += 1
            done.append(t)
        if hit:
            return '\n'.join(done)
    return None


def run(rel, map_):
    _, items = gt.collect_json(rel)
    dst = os.path.join(gt.OUT, rel)
    cur = json.load(open(dst, encoding='utf-8')) if os.path.exists(dst) else None
    out = {}
    replaced = 0
    leftover = {}
    for it in items:
        val = it['text']
        now = None
        if cur is not None:
            node = cur
            try:
                for p in it['path'][:-1]:
                    node = node[p]
                now = node[it['path'][-1]]
            except Exception:
                now = None
        tr = None
        if now is not None and now != val:
            out[it['id']] = now          # sudah pernah diterjemahkan
            continue
        tr = lookup(val, map_)
        if tr is not None and gt.PLACEHOLDER.findall(val) == gt.PLACEHOLDER.findall(tr):
            out[it['id']] = tr
            replaced += 1
        else:
            out[it['id']] = val
            if now == val:
                leftover[val] = leftover.get(val, 0) + 1
    slug = gt.slugify(rel) + '_000000'
    bdir = os.path.join(gt.WORK, slug)
    os.makedirs(bdir, exist_ok=True)
    json.dump(items, open(os.path.join(bdir, 'items.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump({it['id']: it['text'] for it in items},
              open(os.path.join(bdir, 'batch_in.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump(out, open(os.path.join(bdir, 'batch_out.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump({'file': rel, 'skip': 0, 'count': len(items), 'remaining': 0},
              open(os.path.join(bdir, 'meta.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    r = subprocess.run(['python3', 'scripts/gt.py', 'merge', '--batch', bdir],
                       capture_output=True, text=True, cwd=os.path.dirname(gt.WORK))
    ok = r.returncode == 0
    print('%-46s items %-7d baru %-6d sisa %-6d %s' %
          (os.path.basename(rel), len(items), replaced, len(leftover),
           'OK' if ok else 'GAGAL: ' + (r.stdout + r.stderr).strip()[:200]))
    return ok, leftover


if __name__ == '__main__':
    map_ = json.load(open(MAP, encoding='utf-8'))
    targets = sys.argv[1:]
    if not targets:
        targets = ['masterTrans/' + n for n in sorted(os.listdir(os.path.join(gt.SRC, 'masterTrans')))
                   if n.endswith('.json')]
    allleft = {}
    for rel in targets:
        ok, left = run(rel, map_)
        allleft.update(left)
    if allleft:
        json.dump(allleft, open(os.path.join(gt.WORK, 'nested_left.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=0)
        print('sisa distinct:', len(allleft))
