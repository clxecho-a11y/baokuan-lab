"""Rebuild the site data from raw/youtube.json.gz (+ optional Studio data). Runs in the cloud.
  python3 updater/build.py --missing   # list thumbnails that still need their text typed in
  python3 updater/build.py             # rebuild data/*.json and sprites/
"""
import sys, os, json, csv, glob, datetime, subprocess, statistics
sys.path.insert(0, os.path.dirname(__file__))
import common
from common import p, load_json

def main():
    raw = common.load_raw()
    if not raw:
        sys.exit('raw/youtube.json.gz is missing: the Mac mini fetch has not run yet')
    fetched = datetime.datetime.fromisoformat(raw['fetched_at'])
    meta_old = load_json(p('data', 'meta.json'))
    chans = meta_old['chans']
    rows, med = common.rows_from_raw(raw)
    sel = common.pick_thumbs(rows, chans)
    texts = load_json(p('updater', 'thumbtext.json'), {})
    have = {os.path.basename(f)[:-4] for f in glob.glob(p('raw', 'thumbs', '*.jpg'))}
    missing = [v for v in sel if v in have and not texts.get(v)]
    if '--missing' in sys.argv:
        for v in missing:
            print(p('raw', 'thumbs', v + '.jpg'))
        print(f'{len(missing)} thumbnails need text; {len([v for v in sel if v not in have])} selected thumbnails have no image', file=sys.stderr)
        return
    # carry exact publish hours from the old data (sample of 1,314 videos)
    old_rows = load_json(p('data', 'rows.json'), [])
    hours = {r[2]: (r[10], r[11]) for r in old_rows if r[11]}
    out = []
    for r in rows:
        h, ex = hours.get(r['id'], (None, 0))
        out.append([r['c'], r['t'], r['id'], r['views'], r['age'], r['dur'], r['mult'], r['ok'], r['title'], r['pub'], h, ex])
    # thumbnails: only those with an image and text
    gal = [v for v in sel if v in have and texts.get(v)]
    order = {r['id']: (r['c'], 0 if sel[r['id']] == 'top' else 1, -(r['mult'] or 0)) for r in rows if r['id'] in sel}
    gal.sort(key=lambda v: order.get(v, (999, 0, 0)))
    usable = sum(r[7] for r in out)
    if '--force' not in sys.argv and (usable < 5000 or len(gal) < 100):
        sys.exit(f'STOP: only {usable} usable videos and {len(gal)} thumbnails ready; the Mac mini fetch looks incomplete, so the site was left unchanged')
    thumb = {}
    from PIL import Image
    sheets = []
    for i, v in enumerate(gal):
        k, pos = divmod(i, 25)
        if pos == 0:
            sheets.append(Image.new('RGB', (1280, 720), (40, 40, 40)))
        im = Image.open(p('raw', 'thumbs', v + '.jpg')).convert('RGB')
        w, h = im.size
        th = int(w * 9 / 16)
        if th < h:  # hqdefault is 4:3 with black bars
            top = (h - th) // 2
            im = im.crop((0, top, w, top + th))
        im = im.resize((256, 144), Image.LANCZOS)
        sheets[k].paste(im, ((pos % 5) * 256, (pos // 5) * 144))
        thumb[v] = {'kind': sel[v], 'txt': texts[v], 'k': k, 'p': pos}
    os.makedirs(p('sprites'), exist_ok=True)
    for f in glob.glob(p('sprites', 'g*.jpg')):
        os.remove(f)
    for k, im in enumerate(sheets):
        im.save(p('sprites', f'g{k}.jpg'), quality=80, optimize=True)
    gen = fetched.astimezone(common.ET).strftime('%Y-%m-%d')
    meta = dict(meta_old)
    meta.update(gen=gen, med={f'{c}{t}': m for (c, t), m in med.items()}, thumb=thumb)
    comp = load_json(p('updater', 'sources', 'competitors.json'))
    if comp:  # {channel name: [own channels it is compared against]}
        for c in meta['chans']:
            if c['grp'] != 'own' and c['name'] in comp:
                c['vs'] = comp[c['name']]
    with open(p('data', 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))
    with open(p('data', 'rows.json'), 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in out) + '\n]')
    # internal click-rate data
    I = load_json(p('data', 'internal.json'), {})
    sp = p('updater', 'sources', 'studio.csv')
    if os.path.exists(sp):
        titles = {r['id']: r['title'] for r in rows}
        cut = (fetched - datetime.timedelta(days=60)).date().isoformat()
        dec = []
        for d in csv.DictReader(open(sp, encoding='utf-8')):
            try:
                imp, ctr = int(float(d['imp'])), float(d['ctr'])
            except (ValueError, KeyError):
                continue
            if imp < 5000 or d.get('type', 'Long-form') != 'Long-form' or (d.get('pub') or '') < cut:
                continue
            dec.append({'ch': d['ch'], 'id': d['id'], 'pub': d['pub'], 'type': d['type'], 'views': int(float(d['views'] or 0)),
                        'imp': imp, 'ctr': ctr, 'title': d.get('title') or titles.get(d['id'], ''), 'thk': d['ch']})
        if len(dec) >= 50:
            by = {}
            for d in dec:
                by.setdefault(d['ch'], []).append(d['ctr'])
            I['chMed'] = {c: statistics.median(v) for c, v in by.items()}
            I['dec'] = dec
            res = subprocess.run(['node', p('updater', 'ctrlift.js')], input=json.dumps({'dec': dec, 'chMed': I['chMed']}),
                                 capture_output=True, text=True, check=True)
            I['ctrLift'] = json.loads(res.stdout)
            I['decRange'] = [min(d['pub'] for d in dec), max(d['pub'] for d in dec)]
    with open(p('data', 'internal.json'), 'w', encoding='utf-8') as f:
        json.dump(I, f, ensure_ascii=False, separators=(',', ':'))
    print(f'gen {gen}: {len(out)} videos, {sum(r[7] for r in out)} usable, {len(thumb)} thumbnails in {len(sheets)} sprites, '
          f'{len(missing)} thumbnails skipped for missing text, internal dec rows {len(I.get("dec", []))}')

if __name__ == '__main__':
    main()
