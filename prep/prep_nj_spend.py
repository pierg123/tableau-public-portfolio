"""NJ YourMoney agency purchasing (data.nj.gov) -> dashboards/public-data/nj-spend.json + data/public/nj-spend/*.csv

Run from the repo root:
    python3 prep/prep_nj_spend.py
    options: --raw DIR   reuse or keep the download there (default: a temp folder, removed at the end)
             --root DIR  write the outputs under another folder, to compare two builds

Source: the year-by-year file, ubnu-tqu7. The multi-year file (qvvf-qhtv) has the same columns side by side but falls
short from FY2018 on, so it is not used for any chart. Its yearly totals go into year_status.csv as evidence.
"""
import argparse, collections, csv, datetime, io, json, pathlib, re, shutil, tempfile, time, urllib.parse, urllib.request
import pandas as pd

API = 'https://data.nj.gov'
SOURCE, MULTI = 'ubnu-tqu7', 'qvvf-qhtv'
PAGE = 50000
PARTIAL_BELOW = 0.60    # a newest year under this share of the year before counts as partial
MIN_ROW = 1000          # vendors_latest.csv and the page's search table: smallest amount listed
TOP_AGENCIES = 8
BUMP_YEARS, BUMP_RANK = 10, 15

AGENCY = {'NJ INTERDEPARTMENTAL': 'Inter-Departmental Accounts', 'MISC EXECUTIVE COMM': 'Misc. Executive Commissions'}
def agency_name(s):
    s = s.strip()
    return AGENCY.get(s.upper()) or re.sub(r'\b(And|Of|The)\b', lambda m: m[0].lower(), s.title())

# split words the vocabulary test cannot settle, read by eye
SPLITS = {'ADOP TIVE': 'ADOPTIVE', 'ARCH DIOCESE': 'ARCHDIOCESE'}

def sector_name(s):
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r"(?<=[a-z]{2})'S\b", "'s", s)
    return re.sub(r'(?<=\S )(And|Of|The|For|Or|Not)\b', lambda m: m[0].lower(), s) or 'Not stated'

def get(url):
    time.sleep(0.5)      # one request at a time, with a pause
    with urllib.request.urlopen(url, timeout=180) as r: return r.read().decode('utf-8')

def soql(ds, **params):
    return f'{API}/resource/{ds}.csv?' + urllib.parse.urlencode({'$' + k: v for k, v in params.items()})

def download(ds, folder):
    """Page through the dataset until a short page comes back; :id order keeps the pages from overlapping."""
    frames, offset = [], 0
    while True:
        f = folder / f'{ds}_{offset}.csv'
        if not f.exists(): f.write_text(get(soql(ds, limit=PAGE, offset=offset, order=':id')), encoding='utf-8')
        d = pd.read_csv(f, dtype=str, keep_default_na=False); frames.append(d); offset += PAGE
        print(f'  {ds}: {offset - PAGE + len(d):,} rows')
        if len(d) < PAGE: return pd.concat(frames, ignore_index=True)

def to_long(raw):
    """-> one row per agency, sector, vendor and fiscal year; zero rows dropped."""
    d = raw.rename(columns={'department_agency_desc': 'agency', 'commodity_sector_desc': 'sector', 'vendor_name': 'vendor', 'ytd_amt': 'amount'})
    d['through'] = pd.to_datetime(d['fy_through_date'], format='%d-%b-%y')      # amounts are year to date: keep each year's last snapshot
    d = d[d['through'] == d.groupby('fiscal_year')['through'].transform('max')].copy()
    d['amount'] = pd.to_numeric(d['amount'])
    d['fiscal_year'] = d['fiscal_year'].astype(int)
    d['agency'] = d['agency'].map(agency_name)
    d['sector'] = d['sector'].map(sector_name)
    d['vendor'] = d['vendor'].str.replace(r'\s+', ' ', regex=True).str.strip()
    through = d.groupby('fiscal_year')['through'].max().dt.date.astype(str)
    d = d.groupby(['agency', 'sector', 'vendor', 'fiscal_year'], as_index=False)['amount'].sum()
    return d[d['amount'] != 0].reset_index(drop=True), through

def label_fixer(names):
    """The source stores names in two 30-character halves joined by a space, which splits words ("C HILD HEALTH").
    Rejoin the halves when the joined word is known from other names and a half alone is the rarer word."""
    word = lambda s: re.sub(r'[^A-Z0-9]', '', s.upper())
    seen = collections.Counter()
    for n in names:
        parts = [n[:30], n[31:]] if len(n) > 31 and n[30] == ' ' and n[29] != ' ' else [n]
        toks = [t for p in parts for t in p.split()]
        if len(parts) == 2:
            i = len(parts[0].split()); toks = toks[:i - 1] + toks[i + 1:]
        seen.update(word(t) for t in toks)
    def fix(n):
        if not (len(n) > 31 and n[30] == ' ' and n[29] != ' '): return n
        a, b = word(n[:30].split()[-1]), word(n[31:].split()[0])
        if not a or not b: return n
        whole = seen[a + b]
        broken = whole and (min(seen[a], seen[b]) < whole or min(len(a), len(b)) == 1)
        if broken: return n[:30] + n[31:]
        for bad, good in SPLITS.items(): n = n.replace(bad, good)
        return n
    return fix

def multi_year_totals():
    """{fiscal year: total} in the multi-year file, from one aggregate query."""
    info = json.loads(get(f'{API}/api/views/{MULTI}.json'))
    cols = {int(m[1]): c['fieldName'] for c in info['columns'] if (m := re.match(r'fy_?(\d{4})', c['fieldName']))}      # fy_2025, fy2016, fy_2004_2
    row = pd.read_csv(io.StringIO(get(soql(MULTI, select=', '.join(f'sum({c}) as y{y}' for y, c in cols.items()))))).iloc[0]
    return {y: float(row[f'y{y}']) for y in cols}

def year_status(long, through):
    t = long.groupby('fiscal_year').agg(amount=('amount', 'sum'), vendors=('vendor', 'nunique')).reset_index()
    t.insert(1, 'through', t['fiscal_year'].map(through))
    partial = (t['fiscal_year'] == t['fiscal_year'].max()) & (t['amount'] < PARTIAL_BELOW * t['amount'].shift())
    t['status'] = partial.map({False: 'complete', True: 'partial'})
    t['multi_year_file_amount'] = t['fiscal_year'].map(multi_year_totals())
    t['multi_year_file_share'] = (t['multi_year_file_amount'] / t['amount']).round(4)
    return t, int(t.loc[~partial, 'fiscal_year'].max())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--raw'); ap.add_argument('--root', default='.')
    a = ap.parse_args(); ds = SOURCE
    root = pathlib.Path(a.root); out = root / 'data/public/nj-spend'; page = root / 'dashboards/public-data'
    out.mkdir(parents=True, exist_ok=True); page.mkdir(parents=True, exist_ok=True)
    raw_dir = pathlib.Path(a.raw or tempfile.mkdtemp(prefix='nj-spend-')); raw_dir.mkdir(parents=True, exist_ok=True)
    try:
        info = json.loads(get(f'{API}/api/views/{ds}.json'))
        raw = download(ds, raw_dir)
    finally:
        if not a.raw: shutil.rmtree(raw_dir, ignore_errors=True)
    as_of = datetime.datetime.fromtimestamp(info['rowsUpdatedAt'], datetime.timezone.utc).date().isoformat()
    long, through = to_long(raw)
    status, Y = year_status(long, through)
    fix = label_fixer(long['vendor'].unique())
    save = lambda df, name: df.to_csv(out / name, index=False, lineterminator='\n')
    money = lambda df: df.assign(amount=df['amount'].round(2))

    # ---- by year
    ay = long.groupby(['agency', 'fiscal_year'], as_index=False)['amount'].sum(); save(money(ay), 'agency_year.csv')
    sy = long.groupby(['sector', 'fiscal_year'], as_index=False)['amount'].sum(); save(money(sy), 'sector_year.csv')
    save(money(status), 'year_status.csv')
    vy = long.groupby(['fiscal_year', 'vendor'], as_index=False)['amount'].sum().sort_values(['fiscal_year', 'amount', 'vendor'], ascending=[True, False, True])
    vy['rank'] = vy.groupby('fiscal_year').cumcount() + 1
    top = vy[vy['rank'] <= 50].copy(); top['vendor_label'] = top['vendor'].map(fix)
    save(money(top)[['fiscal_year', 'rank', 'vendor', 'vendor_label', 'amount']], 'top_vendors_year.csv')

    # ---- latest complete year
    L = long[long['fiscal_year'] == Y]; total = L['amount'].sum()
    grid = L.groupby(['agency', 'sector'], as_index=False)['amount'].sum(); save(money(grid), 'agency_sector_latest.csv')
    conc = []
    for ag, g in L.groupby('agency'):
        v = g.groupby('vendor')['amount'].sum(); v = v[v > 0].sort_values(ascending=False)
        if len(v): conc.append(dict(agency=ag, fiscal_year=Y, total=round(v.sum(), 2), top10_share=round(v.head(10).sum() / v.sum(), 4), vendor_count=len(v), top_vendor=fix(v.index[0]), top_vendor_share=round(v.iloc[0] / v.sum(), 4)))
    conc = pd.DataFrame(conc).sort_values('total', ascending=False); save(conc, 'vendor_concentration.csv')
    vl = L[L['amount'] >= MIN_ROW].sort_values(['amount', 'vendor'], ascending=[False, True]).copy(); vl['vendor_label'] = vl['vendor'].map(fix)
    save(money(vl)[['vendor', 'vendor_label', 'agency', 'sector', 'amount']], 'vendors_latest.csv')

    # ---- the page's JSON
    keep = long.groupby('agency')['amount'].sum().nlargest(TOP_AGENCIES).index.tolist()
    ay['group'] = ay['agency'].where(ay['agency'].isin(keep), 'Other')
    area = ay.groupby(['fiscal_year', 'group'])['amount'].sum().round(0)
    byears = [y for y in range(Y - BUMP_YEARS + 1, Y + 1)]
    bump = top[top['fiscal_year'].isin(byears) & (top['rank'] <= BUMP_RANK)]
    by_vendor = L.groupby('vendor')['amount'].sum(); first = by_vendor.idxmax()
    names = sorted(vl['vendor_label'].unique()); ags = sorted(vl['agency'].unique()); secs = sorted(vl['sector'].unique())
    ni, ai, si = ({n: i for i, n in enumerate(x)} for x in (names, ags, secs))
    meta = dict(dataset=ds, dataset_name=info['name'], as_of=as_of, retrieved=datetime.date.today().isoformat(), source_rows=len(raw), long_rows=len(long),
                years=[int(long['fiscal_year'].min()), int(long['fiscal_year'].max())], latest=Y, total=round(total), vendors=int((by_vendor > 0).sum()),
                top_agency=conc.iloc[0]['agency'], top_agency_amount=round(L[L['agency'] == conc.iloc[0]['agency']]['amount'].sum()),
                top_vendor=fix(first), top_vendor_amount=round(by_vendor.max()), agency_order=keep + ['Other'], min_row=MIN_ROW,
                listed_share=round(vl['amount'].sum() / total, 4))
    doc = dict(meta=meta, years=status.round(4).to_dict('records'),
               area=[dict(year=int(y), agency=g, amount=v) for (y, g), v in area.items()],
               sectors=[dict(sector=s, amount=round(v)) for s, v in L.groupby('sector')['amount'].sum().sort_values(ascending=False).items()],
               bump=[dict(year=int(y), rank=int(k), vendor=v, amount=round(m)) for y, k, v, m in bump[['fiscal_year', 'rank', 'vendor_label', 'amount']].values.tolist()],
               concentration=conc.drop(columns='fiscal_year').to_dict('records'),
               grid=[dict(agency=g, sector=s, amount=round(m)) for g, s, m in grid.values.tolist()],
               vendors=dict(names=names, agencies=ags, sectors=secs, rows=[[ni[v], ai[g], si[s], round(m)] for v, g, s, m in vl[['vendor_label', 'agency', 'sector', 'amount']].values.tolist()]))
    txt = json.dumps(doc, separators=(',', ':'))
    (page / 'nj-spend.json').write_text(json.dumps(json.loads(txt, parse_constant=lambda c: None), separators=(',', ':')), encoding='utf-8')

    # ---- checks: every aggregate has to add up to the long table
    for nm, s in (('agency_year', ay['amount'].sum()), ('sector_year', sy['amount'].sum())): assert abs(s - long['amount'].sum()) < 1, nm
    assert abs(grid['amount'].sum() - total) < 1 and abs(area.loc[Y].sum() - total) < 10
    for f in out.glob('*.csv'): assert f.stat().st_size < 5e6, f
    print(status.to_string(index=False)); print(json.dumps(meta, indent=1))
    for f in sorted(out.glob('*.csv')): print(f'{f.name:28} {sum(1 for _ in csv.reader(open(f, encoding="utf-8"))) - 1:>7,} rows {f.stat().st_size / 1e3:>8,.0f} KB')
    print('nj-spend.json', round((page / 'nj-spend.json').stat().st_size / 1e3), 'KB')

if __name__ == '__main__': main()
