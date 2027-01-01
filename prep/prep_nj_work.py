"""NJ Department of Labor Labor Market Information spreadsheets -> dashboards/public-data/nj-work.json + data/public/nj-work/*.csv

Run from the repo root:  python3 prep/prep_nj_work.py
Needs pandas and openpyxl. Downloads seven small Excel files to a temp folder (about 1 MB in total).
These are print-formatted sheets (title rows, one block of four rows per area), so every header row is found by
its content: the row whose first cell names the area column, or the row that holds a run of years or months.
"""
import datetime, json, pathlib, re, tempfile, urllib.parse, urllib.request
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'public' / 'nj-work'
BASE = 'https://www.nj.gov/labor/labormarketinformation/assets/PDFs/employ/'
FILES = dict(current='uirate/lfmth.xlsx', hist1='uirate/lfmnth Historical data 2010-2019.xlsx', hist2='uirate/lfmnth Historical data 2020-2025.xlsx',
             state_avg='uirate/anavg.xlsx', county_rates='uirate/unemp_anavg.xlsx', muni='uirate/All Muni Annual Averages 2010-2025.xlsx', industry='ces/stateann.xlsx')
MEASURES = {'labor force': 'labor_force', 'employment': 'employed', 'unemployment': 'unemployed', 'unemployment rate (%)': 'rate'}
COUNTS = ['labor_force', 'employed', 'unemployed']
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
# the ten supersectors as the CES file spells them -> label; together they add up to total nonfarm
SECTORS = {'MINING, LOGGING, AND CONSTRUCTION': 'Construction and mining', 'MANUFACTURING': 'Manufacturing', 'TRADE, TRANSPORTATION, AND UTILITIES': 'Trade, transport, utilities',
           'INFORMATION': 'Information', 'FINANCIAL ACTIVITIES': 'Financial activities', 'PROFESSIONAL AND BUSINESS SERVICES': 'Professional and business',
           'PRIVATE EDUCATION AND HEALTH SERVICES': 'Education and health', 'LEISURE AND HOSPITALITY': 'Leisure and hospitality', 'OTHER SERVICES': 'Other services',
           'GOVERNMENT': 'Government', 'TOTAL NONFARM': 'Total nonfarm'}

def text(v): return re.sub(r'\s+', ' ', v).strip() if isinstance(v, str) else ''
def number(v): return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and pd.notna(v) else None
def as_year(v):
    """2019, 2019.0 and '2025*' are all years; anything else is None."""
    m = re.fullmatch(r'((?:19|20)\d\d)(?:\.0)?\*?', str(v).strip())
    return int(m.group(1)) if m else None

def fetch(folder):
    paths = {}
    for key, rel in FILES.items():
        paths[key] = pathlib.Path(folder) / f'{key}.xlsx'
        with urllib.request.urlopen(BASE + urllib.parse.quote(rel), timeout=60) as r: paths[key].write_bytes(r.read())
    return paths

def sheets(path):
    return {n: [list(r) for r in d.astype(object).where(d.notna(), None).values] for n, d in pd.read_excel(path, sheet_name=None, header=None, engine='openpyxl').items()}

def header_row(rows, first_cell):
    for i, r in enumerate(rows):
        if re.search(first_cell, text(r[0]), re.I): return i
    raise ValueError(f'no header row matching {first_cell}')

def sheet_date(rows):
    return next(r[0] for r in rows[:15] if isinstance(r[0], (datetime.datetime, pd.Timestamp))).strftime('%Y-%m-%d')

def blocks(rows, start, columns):
    """Yield (area, key, {measure: value}). An area is any label row that is not one of the four measures."""
    area, got = None, {}
    def flush():
        for c, key in columns.items():
            rec = {m: number(v[c]) for m, v in got.items()}
            if rec.get('rate') is not None and rec.get('labor_force') is not None: yield area, key, rec
    for r in rows[start:]:
        label = text(r[0])
        if not label: continue
        if label.lower() in MEASURES: got[MEASURES[label.lower()]] = r
        else:
            if area: yield from flush()
            area, got = label, {}
    if area: yield from flush()

def monthly(rows):
    h = header_row(rows, r'LABOR AREA$')
    title = next(text(r[0]) for r in rows if 'LABOR FORCE ESTIMATES FOR' in text(r[0]).upper())
    year = int(re.search(r'(\d{4})', title).group(1)); cols = {}
    for c, v in enumerate(rows[h]):
        if c == 0: continue
        if isinstance(v, (datetime.datetime, pd.Timestamp)): cols[c] = (v.year, v.month)       # current file: real dates, some still in the future and empty
        elif text(v).upper()[:3] in MONTHS and text(v): cols[c] = (year, MONTHS.index(text(v).upper()[:3]) + 1)
    for area, (y, m), rec in blocks(rows, h + 1, cols): yield area, y, m, rec

def annual(rows):
    h = header_row(rows, r'LABOR AREA$')
    return blocks(rows, h + 1, {c: as_year(v) for c, v in enumerate(rows[h]) if c and as_year(v)})

def tidy(df):
    for c in COUNTS:
        if c in df: df[c] = df[c].round().astype('Int64')
    df['rate'] = df['rate'].round(1); return df

def main():
    with tempfile.TemporaryDirectory() as tmp: book = {k: sheets(p) for k, p in fetch(tmp).items()}
    # ---- county and state, monthly
    recs = [dict(area=a, year=y, month=m, **r) for k in ('hist1', 'hist2', 'current') for s in book[k].values() for a, y, m, r in monthly(s)]
    allm = tidy(pd.DataFrame(recs)).drop_duplicates(['area', 'year', 'month'], keep='last')
    cm = allm[allm.area.str.contains(r' County, NJ$')].assign(county=lambda d: d.area.str.replace(' County, NJ', '')).sort_values(['county', 'year', 'month'])
    sm = allm[allm.area == 'New Jersey'].sort_values(['year', 'month'])
    ly, lm = (int(v) for v in sm.iloc[-1][['year', 'month']]); counties = sorted(cm.county.unique())
    # ---- county, annual: counts from 2010 (municipal workbook), rates back to 1990 (rate table)
    ann = tidy(pd.DataFrame([dict(area=a, year=y, **r) for a, y, r in annual(book['muni']['All Counties'])]))
    rows = next(iter(book['county_rates'].values())); h = header_row(rows, r'^COUNTY$')
    rates = pd.DataFrame([dict(area=text(r[0]), year=as_year(v), rate90=number(r[c])) for r in rows[h + 1:] if text(r[0]).endswith(' County') or text(r[0]) == 'New Jersey'
                          for c, v in enumerate(rows[h]) if c and as_year(v) and number(r[c]) is not None])
    ca = rates.merge(ann, on=['area', 'year'], how='left')
    both = ca[ca.rate.notna()]; off = both[(both.rate - both.rate90).abs() > .051]
    ca['rate'] = ca.rate90.round(1); ca['county'] = ca.area.str.replace(' County', ''); ca = ca.drop(columns='rate90').sort_values(['county', 'year'])
    # ---- municipalities, annual: one sheet per county
    mu = []
    for name, rows in book['muni'].items():
        if not name.endswith(' County'): continue
        mu += [dict(municipality=a, county=name.replace(' County', ''), year=y, **r) for a, y, r in annual(rows) if a != name and r['labor_force'] > 0]
    mu = tidy(pd.DataFrame(mu)).sort_values(['county', 'municipality', 'year']); my = int(mu.year.max()); ml = mu[mu.year == my]
    # ---- statewide jobs by supersector, annual, thousands -> jobs
    ind = []
    for rows in book['industry'].values():
        h = next(i for i, r in enumerate(rows) if sum(as_year(v) is not None for v in r[1:]) >= 3)
        for r in rows[h + 1:]:
            if text(r[0]) in SECTORS:
                ind += [dict(industry=SECTORS[text(r[0])], year=as_year(v), jobs=round(number(r[c]) * 1000)) for c, v in enumerate(rows[h]) if c and as_year(v) and number(r[c]) is not None]
    ind = pd.DataFrame(ind).sort_values(['industry', 'year']); iy = int(ind.year.max())
    # ---- checks: stop rather than write something wrong
    assert len(counties) == 21, counties
    assert set(ind.industry) == set(SECTORS.values())
    assert not mu.duplicated(['county', 'municipality', 'year']).any()
    assert ml.county.nunique() == 21
    for n, d in (('monthly', allm), ('municipal', mu)):
        gap = (100 * d.unemployed.astype(float) / d.labor_force.astype(float) - d.rate).abs(); print(f'check {n}: published rate vs unemployed / labor force, largest gap {gap.max():.3f} points')
    latest = cm[(cm.year == ly) & (cm.month == lm)]; st = sm.iloc[-1]
    assert len(latest) == 21
    print(f'check counties add up to the state ({ly}-{lm:02d}): labor force {latest.labor_force.sum():,} vs {st.labor_force:,}, employed {latest.employed.sum():,} vs {st.employed:,}')
    sec = ind[ind.industry != 'Total nonfarm'].groupby('year').jobs.sum(); tot = ind[ind.industry == 'Total nonfarm'].set_index('year').jobs
    print(f'check ten supersectors vs total nonfarm, largest gap {(sec - tot).abs().max():,} jobs')
    print(f'check county annual rates in two files: {len(both)} compared, {len(off)} differ')
    rows = next(iter(book['state_avg'].values())); srate = {as_year(r[0]): number(r[5]) for r in rows if as_year(r[0])}
    nj = ca[ca.county == 'New Jersey'].set_index('year').rate
    print('check statewide annual rate vs the state table, years that differ:', [y for y in nj.index if srate.get(y) is not None and abs(srate[y] - nj[y]) > .051])
    # ---- write
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ['labor_force', 'employed', 'unemployed', 'rate']
    cm[['county', 'year', 'month'] + cols].to_csv(OUT / 'county_monthly.csv', index=False)
    sm[['year', 'month'] + cols].to_csv(OUT / 'state_monthly.csv', index=False)
    ca[['county', 'year'] + cols].to_csv(OUT / 'county_annual.csv', index=False)
    mu[['municipality', 'county', 'year', 'rate', 'labor_force', 'employed', 'unemployed']].to_csv(OUT / 'municipal_annual.csv', index=False)
    ind.to_csv(OUT / 'state_industry_annual.csv', index=False)
    rec = lambda d: json.loads(d.to_json(orient='records'))
    seen = {(int(a), int(b)) for a, b in zip(sm.year, sm.month)}
    missing = [f'{y}-{m:02d}' for y in range(2010, ly + 1) for m in range(1, 13) if (y, m) <= (ly, lm) and (y, m) not in seen]
    meta = dict(latest=f'{ly}-{lm:02d}', published=sheet_date(next(iter(book['current'].values()))), counties=len(counties), municipalities=len(ml), muni_year=my, industry_year=iy, missing_months=missing,
                jobs_base=int(tot[2019]), jobs_latest=int(tot[iy]))
    json.dump(dict(meta=meta, state=rec(sm[['year', 'month'] + cols]), latest=rec(latest[['county'] + cols]),
                   county_monthly={c: [[int(a), int(b), float(r)] for a, b, r in zip(g.year, g.month, g.rate)] for c, g in cm.groupby('county')},
                   county_annual=rec(ca[(ca.year == my) & (ca.county != 'New Jersey')][['county', 'rate']]), muni=rec(ml[['municipality', 'county', 'rate', 'labor_force', 'unemployed']]),
                   industry=rec(ind)), open(ROOT / 'dashboards' / 'public-data' / 'nj-work.json', 'w'), separators=(',', ':'))
    print('latest month:', meta['latest'], '| file dated', meta['published'], '| months with no data:', missing)
    print(len(counties), 'counties:', ', '.join(counties))
    print(len(ml), 'municipalities in', my, '|', len(mu), 'municipal rows |', len(ind), 'industry rows, latest year', iy)

if __name__ == '__main__': main()
