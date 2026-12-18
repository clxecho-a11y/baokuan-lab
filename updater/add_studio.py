"""Merge YouTube Studio rows (read from the 縮略圖點擊率數據 sheet) into updater/sources/studio.csv.
Input: a JSON file of {"<channel tab name>": [[videoId, 發布日, Views, Impressions, CTR(%), Content Type], ...], ...}
Revenue and RPM are never read or stored.
  python3 updater/add_studio.py /tmp/studio_new.json
"""
import sys, os, csv, json
sys.path.insert(0, os.path.dirname(__file__))
from common import p
path = p('updater', 'sources', 'studio.csv')
rows = {}
if os.path.exists(path):
    for d in csv.DictReader(open(path, encoding='utf-8')):
        rows[d['id']] = d
new = json.load(open(sys.argv[1], encoding='utf-8'))
n = 0
for tab, L in new.items():
    ch = tab.strip()  # keep the sheet tab name, e.g. 天亮論政——章天亮
    for r in L:
        if len(r) < 6 or not r[0] or r[0] == 'Video ID':
            continue
        vid, pub, views, imp, ctr, typ = r[:6]
        rows[vid] = {'id': vid, 'ch': ch, 'pub': pub, 'views': str(views).replace(',', ''), 'imp': str(imp).replace(',', ''),
                     'ctr': ctr, 'type': typ}
        n += 1
with open(path, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['id', 'ch', 'pub', 'views', 'imp', 'ctr', 'type'])
    w.writeheader()
    for d in sorted(rows.values(), key=lambda d: d['pub'] or '', reverse=True):
        w.writerow({k: d.get(k, '') for k in w.fieldnames})
print(f'merged {n} rows, studio.csv now has {len(rows)} videos')
