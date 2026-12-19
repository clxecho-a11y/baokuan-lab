"""Turn the 縮略圖點擊率數據 sheet (downloaded as .xlsx) into the input add_studio.py takes.
Reads only columns C (Video ID), E (發布日), F (Views), O (Impressions), P (CTR(%)), R (Content Type).
Columns M and N (收益、RPM) are never read or stored. A tab whose headers don't match is skipped.
  python3 updater/studio_from_xlsx.py <file.xlsx | file with base64 text> /tmp/studio_new.json
"""
import sys, json, base64, io, datetime
import openpyxl

src, out = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
if not raw.startswith(b'PK'):  # base64 text, possibly inside a JSON tool result
    txt = raw.decode('utf-8', 'ignore').strip()
    i = txt.find('UEsD')  # base64 of 'PK\x03\x04'
    raw = base64.b64decode(''.join(txt[i:].split()).split('"')[0])
wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
COLS = {'C': 3, 'E': 5, 'F': 6, 'O': 15, 'P': 16, 'R': 18}
res, skipped = {}, []
def val(v):
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime('%Y-%m-%d')
    return '' if v is None else str(v).strip()
for ws in wb.worksheets:
    if '平均流量' in ws.title:
        continue
    rows = []
    head = None
    for r in ws.iter_rows(min_row=1, max_row=400, max_col=18, values_only=True):
        r = list(r) + [None] * (18 - len(r))
        g = {k: r[c - 1] for k, c in COLS.items()}  # M, N never touched
        if head is None:
            head = g
            ok = 'video' in val(g['C']).lower() and 'impression' in val(g['O']).lower() and 'ctr' in val(g['P']).lower()
            if not ok:
                skipped.append(ws.title)
                break
            continue
        vid = val(g['C'])
        if not vid or len(vid) != 11:
            continue
        try:
            ctr = float(val(g['P']).rstrip('%'))
        except ValueError:
            continue
        rows.append([vid, val(g['E'])[:10], val(g['F']), val(g['O']), ctr, val(g['R'])])
    if rows:
        cs = sorted(r[4] for r in rows)
        k = 100 if cs[len(cs) // 2] < 1 else 1  # tab stores CTR as a fraction (0.1127) instead of 11.27
        for r in rows:
            r[4] = f'{r[4] * k:.2f}'
        res[ws.title] = rows
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(f'{sum(map(len, res.values()))} rows from {len(res)} tabs' + (f'; skipped (headers differ): {", ".join(skipped)}' if skipped else ''))
