"""Shared helpers for the weekly update (used on the Mac mini and in the cloud)."""
import json, statistics, os, datetime, gzip
from zoneinfo import ZoneInfo

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ET = ZoneInfo('America/New_York')
WINDOW_DAYS = 185          # keep about half a year
MIN_AGE = 5                # videos younger than this are not used for patterns
HIT = 2.0                  # hit = views >= 2x channel/type median

def p(*a):
    return os.path.join(ROOT, *a)

def load_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default

def load_raw():
    path = p('raw', 'youtube.json.gz')
    if not os.path.exists(path):
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return json.load(f)

def channels():
    return load_json(p('data', 'meta.json'))['chans']

def rows_from_raw(raw):
    """raw = parsed raw/youtube.json. Returns list of dict rows with age/mult/ok."""
    fetched = datetime.datetime.fromisoformat(raw['fetched_at'])
    out, seen = [], set()
    for c in raw['channels']:
        ci = c['i']
        for v in c['videos']:
            key = (ci, v['id'])
            if key in seen:
                continue
            seen.add(key)
            age = None
            pub = None
            if v.get('ts'):
                t = datetime.datetime.fromtimestamp(v['ts'], datetime.timezone.utc)
                age = round((fetched - t).total_seconds() / 86400, 1)
                pub = t.astimezone(ET).strftime('%Y-%m-%d')
            if age is not None and age > WINDOW_DAYS:
                continue
            out.append(dict(c=ci, t=v['t'], id=v['id'], views=v.get('views'), age=age,
                            dur=v.get('dur'), mem=1 if v.get('mem') else 0, live=1 if v.get('live') else 0,
                            title=v.get('title') or '', pub=pub))
    # a video listed both as long video and as a short: keep the long one
    longs = set((r['c'], r['id']) for r in out if r['t'] == 'v')
    out = [r for r in out if not (r['t'] == 's' and (r['c'], r['id']) in longs)]
    def usable(r):
        return r['views'] is not None and not r['mem'] and (r['age'] or 0) >= MIN_AGE and not r['live']
    groups = {}
    for r in out:
        if usable(r):
            groups.setdefault((r['c'], r['t']), []).append(r['views'])
    med = {k: statistics.median(v) for k, v in groups.items() if len(v) >= 8}
    for r in out:
        m = med.get((r['c'], r['t']))
        r['mult'] = round(r['views'] / m, 2) if (m and r['views'] is not None) else None
        r['ok'] = 1 if (usable(r) and m) else 0
    return out, med

def pick_thumbs(rows, chans):
    """Which videos get a thumbnail on the 縮圖牆. Same rule as the first version:
    own channels: best 8 long + 4 Shorts, worst 3 long + 1 Short;
    competitors and news networks: best 4 long + 2 Shorts."""
    grp = {c['i']: c['grp'] for c in chans}
    sel = {}
    by = {}
    for r in rows:
        if r['ok'] and r['mult'] is not None:
            by.setdefault((r['c'], r['t']), []).append(r)
    for (ci, t), L in by.items():
        L.sort(key=lambda r: r['mult'], reverse=True)
        own = grp.get(ci) == 'own'
        ntop = (8 if t == 'v' else 4) if own else (4 if t == 'v' else 2)
        for r in L[:ntop]:
            sel[r['id']] = 'top'
        if own:
            nlow = 3 if t == 'v' else 1
            for r in L[-nlow:]:
                if r['id'] not in sel:
                    sel[r['id']] = 'low'
    return sel
