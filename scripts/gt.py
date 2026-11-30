#!/usr/bin/env python3
"""Gakumas EN->ID helper: extract / merge translation batches.

JSON side : localization.json, generic.json, genericTrans/index/*, masterTrans/*
TXT side  : resource/*.txt  -> hanya nilai text= / title= / choice text= yang diubah.

Usage:
  python3 gt.py files
  python3 gt.py extract --file localization.json [--skip N] [--limit N] [--size N]
  python3 gt.py extract --file resource/adv_dear_atbm_013.txt [--size N]
  python3 gt.py merge --batch work/<slug>
  python3 gt.py status
  python3 gt.py roundtrip --file resource/adv_dear_atbm_013.txt
"""
import argparse
import json
import os
import re
import shutil

SRC = os.path.expanduser('~/gakumas-en/local-files')
OUT = os.path.expanduser('~/gakumas-id/local-files')
WORK = os.path.expanduser('~/gakumas-id/work')
PROGRESS = os.path.join(WORK, 'progress.json')

FLAT = ('localization.json', 'generic.json')
FLAT_PREFIX = 'genericTrans/index/'
MASTER = 'masterTrans/'

HAS_LETTER = re.compile(r'[A-Za-z]')
NAME_RE = re.compile(r'^(\{[^}]*\}|[A-Z][a-z]+)$')


def names_set():
    p = os.path.join(SRC, 'masterTrans/Character.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception:
        return set()
    s = set()
    for r in d.get('data', []):
        for k in ('lastName', 'firstName', 'alphabetLastName', 'alphabetFirstName'):
            v = (r.get(k) or '').strip()
            if v:
                s.add(v)
    return s


# ---------------------------------------------------------------- json side
def iter_targets():
    for f in FLAT:
        if os.path.exists(os.path.join(SRC, f)):
            yield f
    d = os.path.join(SRC, FLAT_PREFIX)
    if os.path.isdir(d):
        for n in sorted(os.listdir(d)):
            if n.endswith('.json'):
                yield FLAT_PREFIX + n
    d = os.path.join(SRC, MASTER)
    if os.path.isdir(d):
        for n in sorted(os.listdir(d)):
            if n.endswith('.json'):
                yield MASTER + n


def translatable(s):
    return isinstance(s, str) and bool(HAS_LETTER.search(s))


def collect_json(rel):
    d = json.load(open(os.path.join(SRC, rel), encoding='utf-8'))
    items = []
    if rel in FLAT or rel.startswith(FLAT_PREFIX):
        for k, v in d.items():
            if translatable(v):
                items.append({'id': k, 'path': [k], 'text': v})
        return d, items
    used = set()
    for i, row in enumerate(d.get('data', [])):
        if not isinstance(row, dict):
            continue
        # Nested dict/array ikut dijelajahi: deskripsi skill/item disimpan di
        # produceDescriptions/*/text, customizeProduceDescriptions/*, dst.
        for k, v in row.items():
            for path, text in _walk(v, ['data', i, k]):
                if not translatable(text):
                    continue
                iid = f'{row.get("id", i)}#{"|".join(str(p) for p in path[2:])}'
                if iid in used:  # id baris duplikat: tambah indeks baris biar unik
                    iid = f'{iid}#{i}'
                used.add(iid)
                items.append({'id': iid, 'path': path, 'text': text})
    return d, items


def _walk(node, path):
    """-> [(path, nilai string)] untuk semua nilai skalar di dalam node."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, path + [k])
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, path + [i])
    elif isinstance(node, str):
        yield path, node


# ----------------------------------------------------------------- txt side
TXT_END = {
    'message': r' (?:name|se|clip|hide|speaker|wait|speed)=',
    'narration': r' (?:clip|hide|wait)=',
}


def txt_spans(line):
    """-> list of (start, end, key) hanya untuk nilai yang boleh diterjemahkan."""
    out = []
    m = re.match(r'^\[([a-z_0-9]+)', line)
    if not m:
        return out
    tag = m.group(1)
    if tag == 'choicegroup':
        for j, mm in enumerate(re.finditer(r'\[choice text=(.*?)\]', line)):
            out.append((mm.start(1), mm.end(1), f'c{j}'))
    elif tag in TXT_END:
        mm = re.search(r'^\[' + tag + r' text=(.*?)(?=' + TXT_END[tag] + r'|\])', line)
        if mm:
            out.append((mm.start(1), mm.end(1), 't'))
    elif tag == 'title':
        mm = re.search(r'^\[title title=(.*?)(?= clip=|\])', line)
        if mm:
            out.append((mm.start(1), mm.end(1), 't'))
    return out


def collect_txt(rel, skip_names=True):
    lines = open(os.path.join(SRC, rel), encoding='utf-8').read().splitlines(True)
    names = names_set() if skip_names else set()
    items = []
    for i, line in enumerate(lines):
        for (s, e, key) in txt_spans(line):
            val = line[s:e]
            if not HAS_LETTER.search(val):
                continue
            # Pilihan dialog selalu teks UI, jadi jangan disaring sebagai nama.
            if skip_names and not key.startswith('c') and (val in names or NAME_RE.match(val)):
                continue
            items.append({'id': f'L{i}:{key}', 'line': i, 'start': s, 'end': e, 'text': val})
    return lines, items


def is_txt(rel):
    return rel.startswith('resource/') and rel.endswith('.txt')


# ------------------------------------------------------------------- helpers
def safe_dst(rel):
    """Tolak menulis kalau path output ternyata menembus folder sumber."""
    dst = os.path.join(OUT, rel)
    real_out = os.path.realpath(dst)
    if real_out.startswith(os.path.realpath(SRC) + os.sep):
        raise SystemExit(f'FATAL: output {real_out} menembus folder sumber. Cek symlink di {OUT}.')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    return dst


PLACEHOLDER = re.compile(r'\{[^{}]*\}|<[^<>]*>|%[sd]|\\n|\\r')


def normalize_newlines(rel, items, out):
    """Samakan konvensi newline dengan sumber: escape \\n vs newline asli."""
    esc, real = '\\n', '\n'
    fixed = 0
    for it in items:
        src, new = it['text'], out[it['id']]
        if esc in new and esc not in src:
            out[it['id']] = new.replace(esc, real)
            fixed += 1
        elif real in new and real not in src:
            out[it['id']] = new.replace(real, esc)
            fixed += 1
    return fixed


def validate(rel, items, out, errors):
    """Cek integritas batch_out sebelum ditulis. Returns list of problems."""
    problems = []
    for it in items:
        src, new = it['text'], out[it['id']]
        if is_txt(rel):
            # parser game: '[' ']' '=' tidak boleh nambah liar di dalam nilai teks
            for ch in '[]=':
                if new.count(ch) > src.count(ch):
                    problems.append(f'{it["id"]}: karakter {ch!r} nambah liar '
                                    f'({src.count(ch)} -> {new.count(ch)})')
            if src.count('\\n') != new.count('\\n'):
                problems.append(f'{it["id"]}: jumlah escape \\n beda '
                                f'({src.count("\\n")} -> {new.count("\\n")})')
            if src.count('\\r') != new.count('\\r'):
                problems.append(f'{it["id"]}: jumlah escape \\r beda')
        else:
            if PLACEHOLDER.findall(src) != PLACEHOLDER.findall(new):
                problems.append(f'{it["id"]}: placeholder/markup berubah '
                                f'({PLACEHOLDER.findall(src)} -> {PLACEHOLDER.findall(new)})')
    return problems


def slugify(rel):
    return re.sub(r'[^a-zA-Z0-9]+', '_', rel).strip('_')


def collect(rel, skip_names=True):
    return collect_txt(rel, skip_names) if is_txt(rel) else collect_json(rel)


def load_progress():
    if os.path.exists(PROGRESS):
        return json.load(open(PROGRESS, encoding='utf-8'))
    return {}


def save_progress(p):
    json.dump(p, open(PROGRESS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ commands
def cmd_files(a):
    total = 0
    for rel in iter_targets():
        _, items = collect_json(rel)
        total += len(items)
        print(f'{len(items):7d}  {rel}')
    print(f'{total:7d}  TOTAL json')
    if a.txt:
        t = 0
        for n in sorted(os.listdir(os.path.join(SRC, 'resource'))):
            if not n.endswith('.txt'):
                continue
            _, items = collect_txt('resource/' + n, a.skip_names)
            t += len(items)
            if a.verbose:
                print(f'{len(items):7d}  resource/{n}')
        print(f'{t:7d}  TOTAL txt')


def cmd_extract(a):
    _, items = collect(a.file, a.skip_names)
    items = items[a.skip:]
    if a.limit:
        items = items[:a.limit]
    batch = items[:a.size]
    slug = f'{slugify(a.file)}_{a.skip:06d}'
    bdir = os.path.join(WORK, slug)
    os.makedirs(bdir, exist_ok=True)
    json.dump(items, open(os.path.join(bdir, 'items.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    payload = {it['id']: it['text'] for it in batch}
    json.dump(payload, open(os.path.join(bdir, 'batch_in.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    meta = {'file': a.file, 'skip': a.skip, 'count': len(batch),
            'remaining': max(0, len(items) - len(batch))}
    json.dump(meta, open(os.path.join(bdir, 'meta.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(meta))
    print(os.path.join(bdir, 'batch_in.json'))


def write_json_batch(bdir, meta, items, out):
    rel = meta['file']
    src = os.path.join(SRC, rel)
    dst = safe_dst(rel)
    if not os.path.exists(dst):
        shutil.copy2(src, dst)
    d = json.load(open(dst, encoding='utf-8'))
    for it in items:
        node = d
        for p in it['path'][:-1]:
            node = node[p]
        node[it['path'][-1]] = out[it['id']]
    json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)


def write_txt_batch(bdir, meta, items, out):
    rel = meta['file']
    lines = open(os.path.join(SRC, rel), encoding='utf-8').read().splitlines(True)
    by_line = {}
    for it in items:
        by_line.setdefault(it['line'], []).append(it)
    for ln, its in by_line.items():
        line = lines[ln]
        for it in sorted(its, key=lambda x: -x['start']):
            line = line[:it['start']] + out[it['id']] + line[it['end']:]
        lines[ln] = line
    dst = safe_dst(rel)
    open(dst, 'w', encoding='utf-8', newline='').write(''.join(lines))


def cmd_merge(a):
    bdir = a.batch
    meta = json.load(open(os.path.join(bdir, 'meta.json'), encoding='utf-8'))
    items = json.load(open(os.path.join(bdir, 'items.json'), encoding='utf-8'))[:meta['count']]
    out = json.load(open(os.path.join(bdir, 'batch_out.json'), encoding='utf-8'))
    missing = [it['id'] for it in items if it['id'] not in out]
    if missing:
        raise SystemExit(f'FATAL: {len(missing)} id hilang: {missing[:5]}')

    rel = meta['file']
    fixed = normalize_newlines(rel, items, out)
    if fixed:
        print(f'  (normalisasi newline: {fixed} entri)')
    problems = validate(rel, items, out, None)
    if problems:
        print('VALIDASI GAGAL:')
        for p in problems[:20]:
            print(' -', p)
        raise SystemExit(f'{len(problems)} masalah, merge dibatalkan.')

    if is_txt(rel):
        write_txt_batch(bdir, meta, items, out)
    else:
        write_json_batch(bdir, meta, items, out)

    prog = load_progress()
    prog[rel] = meta['skip'] + meta['count']
    save_progress(prog)
    print(f'merged {meta["count"]} -> {os.path.join(OUT, rel)} (progress={prog[rel]})')


def cmd_roundtrip(a):
    """Identity merge: hasil harus byte-identical dengan sumber."""
    rel = a.file
    lines, items = collect(rel, a.skip_names)
    bdir = os.path.join(WORK, '_roundtrip')
    os.makedirs(bdir, exist_ok=True)
    out = {it['id']: it['text'] for it in items}
    meta = {'file': rel, 'skip': 0, 'count': len(items), 'remaining': 0}
    write_txt_batch(bdir, meta, items, out)
    src = open(os.path.join(SRC, rel), 'rb').read()
    dst = open(os.path.join(OUT, rel), 'rb').read()
    print(f'{rel}: {len(items)} spans, {len(src)} vs {len(dst)} bytes, identical={src == dst}')


def cmd_status(a):
    prog = load_progress()
    for rel in iter_targets():
        _, items = collect_json(rel)
        done = prog.get(rel, 0)
        print(f'{"OK " if done >= len(items) else "   "}{done:7d}/{len(items):7d}  {rel}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    f = sub.add_parser('files')
    f.add_argument('--txt', action='store_true')
    f.add_argument('--verbose', action='store_true')
    f.add_argument('--skip-names', action='store_true', default=True)
    f.set_defaults(fn=cmd_files)

    e = sub.add_parser('extract')
    e.add_argument('--file', required=True)
    e.add_argument('--skip', type=int, default=0)
    e.add_argument('--limit', type=int, default=0)
    e.add_argument('--size', type=int, default=60)
    e.add_argument('--skip-names', action='store_true', default=True)
    e.set_defaults(fn=cmd_extract)

    m = sub.add_parser('merge')
    m.add_argument('--batch', required=True)
    m.set_defaults(fn=cmd_merge)

    r = sub.add_parser('roundtrip')
    r.add_argument('--file', required=True)
    r.add_argument('--skip-names', action='store_true', default=True)
    r.set_defaults(fn=cmd_roundtrip)

    s = sub.add_parser('status')
    s.set_defaults(fn=cmd_status)

    args = ap.parse_args()
    args.fn(args)
