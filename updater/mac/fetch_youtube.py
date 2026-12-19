"""Weekly YouTube fetch for 爆款標題與縮圖實驗室. Runs on the Mac mini (no AI tokens).
Reads the channel list from data/meta.json, lists each channel's Videos / Shorts / Live tabs
with yt-dlp (public data only, no login, no cookies), writes raw/youtube.json and downloads
the thumbnails that the 縮圖牆 needs into raw/thumbs/.
Usage:  python3 updater/mac/fetch_youtube.py
"""
import sys, os, json, time, datetime, urllib.request, gzip
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import common
import yt_dlp

TABS = [('videos', 'v', 600), ('shorts', 's', 400), ('streams', 'v', 300)]
SHORTS_PER_CHANNEL = 60   # newest Shorts per channel to keep looked up
SHORTS_MAX = 400          # cap per run; the cache fills the rest over the following weeks
SHORTS_GAP = 2.5          # seconds between lookups, to stay gentle with YouTube
STOP_AFTER_FAILS = 8      # stop the lookups after this many failures in a row (YouTube is slowing us down)

class QuietLog:
    """For the one-by-one Shorts lookups: remember the last error instead of printing hundreds of lines."""
    last = ''
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): self.last = str(msg)[:160]

class Log:
    """Keep yt-dlp quiet; a channel without a Shorts or Live tab is normal, not an error."""
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg):
        if 'does not have a' not in msg:
            print(msg, file=sys.stderr)

def list_tab(ydl, cid, tab, limit):
    url = f'https://www.youtube.com/channel/{cid}/{tab}'
    try:
        info = ydl.extract_info(url, download=False)
    except Exception as e:
        return None, str(e)[:200]
    out = []
    for e in (info or {}).get('entries') or []:
        if not e or not e.get('id'):
            continue
        out.append(dict(id=e['id'], title=e.get('title'), views=e.get('view_count'),
                        dur=e.get('duration'), ts=e.get('timestamp'),
                        mem=(e.get('availability') in ('subscriber_only', 'premium_only')),
                        live=(e.get('live_status') in ('is_live', 'is_upcoming'))))
    return out[:limit], None

def main():
    chans = common.channels()
    os.makedirs(common.p('raw', 'thumbs'), exist_ok=True)
    opts = {'logger': Log(), 'extract_flat': 'in_playlist', 'skip_download': True, 'quiet': True, 'no_warnings': True,
            'ignoreerrors': False, 'playlistend': 600,
            'extractor_args': {'youtubetab': {'approximate_date': ['']}}}
    result = {'fetched_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
              'channels': []}
    with yt_dlp.YoutubeDL(opts) as ydl:
        for c in chans:
            vids, errs = [], []
            if not str(c.get('id', '')).startswith('UC'):
                # no YouTube channel ID on file (e.g. crowdlens): skip quietly instead of asking YouTube for "-/videos"
                result['channels'].append({'i': c['i'], 'name': c['name'], 'videos': [], 'errors': [], 'skipped': True})
                continue
            for tab, t, limit in TABS:
                L, err = list_tab(ydl, c['id'], tab, limit)
                if err:
                    # a channel without a Shorts or Live tab is normal
                    if 'does not have a' not in err:
                        errs.append(f'{tab}: {err}')
                    continue
                for v in L:
                    v['t'] = t
                vids += L
                time.sleep(1.5)
            result['channels'].append({'i': c['i'], 'name': c['name'], 'videos': vids, 'errors': errs})
            print(f"{c['name']}: {len(vids)} videos" + (f"  ({'; '.join(errs)})" if errs else ''), flush=True)
    # The Shorts tab list has no view counts or dates, so look up the newest Shorts one by one
    # (public watch pages, no login). Results are cached so older Shorts are not looked up again.
    sc_path = common.p('raw', 'shorts_cache.json')
    cache = common.load_json(sc_path, {}) or {}
    now = time.time()
    per = []  # each channel's newest Shorts that need a lookup
    for c in result['channels']:
        L, n = [], 0
        for v in c['videos']:
            if v['t'] != 's' or n >= SHORTS_PER_CHANNEL:
                continue
            n += 1
            e = cache.get(v['id'])
            fresh = e and (now - e.get('at', 0) < 6 * 86400 or (e.get('ts') and now - e['ts'] > 30 * 86400))
            if not fresh:
                L.append(v['id'])
        per.append(L)
    todo = []  # take turns across channels, so every channel gets some each week
    for i in range(SHORTS_PER_CHANNEL):
        todo += [L[i] for L in per if i < len(L)]
    todo = todo[:SHORTS_MAX]
    looked, blocked, why = 0, False, ''
    if todo:
        qlog = QuietLog()
        dopts = {'logger': qlog, 'quiet': True, 'no_warnings': True, 'skip_download': True}
        fails = 0
        with yt_dlp.YoutubeDL(dopts) as dydl:
            for vid in todo:
                try:
                    info = dydl.extract_info(f'https://www.youtube.com/shorts/{vid}', download=False, process=False)
                    cache[vid] = {'v': info.get('view_count'), 'ts': info.get('timestamp'), 'd': info.get('duration'), 'at': int(now)}
                    looked += 1
                    fails = 0
                except Exception as e:
                    msg = str(e)
                    low = msg.lower()
                    fails += 1
                    if 'confirm you' in low or 'not a bot' in low or 'try again later' in low or '429' in low or fails >= STOP_AFTER_FAILS:
                        # YouTube wants a check or is slowing us down: stop here, never work around it
                        blocked, why = True, (msg or qlog.last)[:160]
                        break
                time.sleep(SHORTS_GAP)
    cache = {k: e for k, e in cache.items() if not e.get('ts') or now - e['ts'] < 220 * 86400}
    with open(sc_path, 'w') as f:
        json.dump(cache, f, separators=(',', ':'))
    for c in result['channels']:
        for v in c['videos']:
            e = cache.get(v['id']) if v['t'] == 's' else None
            if e:
                if v.get('views') is None and e.get('v') is not None:
                    v['views'] = e['v']
                if not v.get('ts') and e.get('ts'):
                    v['ts'] = e['ts']
                if not v.get('dur') and e.get('d'):
                    v['dur'] = e['d']
    print(f'Shorts looked up one by one: {looked} of {len(todo)}' + (f'  (stopped early, YouTube is slowing down lookups; the rest wait for next week: {why})' if blocked else ''), flush=True)
    # Shorts (and some tab entries) come without a date: use the first week we saw them,
    # seeded from the dates in the current site data on the first run.
    fs_path = common.p('raw', 'first_seen.json')
    first_seen = common.load_json(fs_path, None)
    now = time.time()
    if first_seen is None:
        first_seen = {}
        meta = common.load_json(common.p('data', 'meta.json'))
        gen = datetime.datetime.fromisoformat(meta['gen'] + 'T12:00:00-05:00').timestamp()
        for r in common.load_json(common.p('data', 'rows.json'), []):
            if r[4] is not None:
                first_seen[r[2]] = int(gen - r[4] * 86400)
    for c in result['channels']:
        for v in c['videos']:
            if not v.get('ts'):
                if v['id'] not in first_seen:
                    first_seen[v['id']] = int(now - 3.5 * 86400)  # new since last week: about half a week old
                v['ts'] = first_seen[v['id']]
                v['ts_guess'] = 1
    cutoff_fs = now - 220 * 86400
    first_seen = {k: t for k, t in first_seen.items() if t >= cutoff_fs}
    with open(fs_path, 'w') as f:
        json.dump(first_seen, f, separators=(',', ':'))
    os.makedirs(common.p('raw', 'thumbs'), exist_ok=True)
    cutoff = time.time() - 200 * 86400   # keep only about the last 200 days
    for c in result['channels']:
        c['videos'] = [v for v in c['videos'] if not v.get('ts') or v['ts'] >= cutoff]
    with gzip.open(common.p('raw', 'youtube.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, separators=(',', ':'))
    rows, _ = common.rows_from_raw(result)
    sel = common.pick_thumbs(rows, chans)
    got = 0
    for vid in sel:
        dest = common.p('raw', 'thumbs', vid + '.jpg')
        if os.path.exists(dest):
            continue
        for name in ('hqdefault', 'mqdefault'):
            try:
                with urllib.request.urlopen(f'https://i.ytimg.com/vi/{vid}/{name}.jpg', timeout=20) as r:
                    data = r.read()
                if len(data) > 3000:
                    open(dest, 'wb').write(data); got += 1
                    break
            except Exception:
                pass
    removed = 0
    for f in os.listdir(common.p('raw', 'thumbs')):
        if f.endswith('.jpg') and f[:-4] not in sel:
            os.remove(common.p('raw', 'thumbs', f)); removed += 1
    print(f'thumbnails selected {len(sel)}, newly downloaded {got}, removed {removed} no longer needed')
    bad = [c['name'] for c in result['channels'] if not c['videos'] and not c.get('skipped')]
    if bad:
        print('NO VIDEOS for: ' + '、'.join(bad))

if __name__ == '__main__':
    main()
