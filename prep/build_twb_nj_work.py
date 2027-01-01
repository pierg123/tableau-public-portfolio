"""Build tableau/nj-work.twb and tableau/nj-work.twbx from data/public/nj-work/*.csv.

Run from the repo root, after prep/prep_nj_work.py:  python3 prep/build_twb_nj_work.py
Writes the CSVs the workbook reads to tableau/Data/nj-work/.
"""
import pathlib, sys
import xml.etree.ElementTree as ET
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from twb import DataSource, Sheet, Dashboard, workbook_xml, write_csv, package

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT, NAME = ROOT / 'data' / 'public' / 'nj-work', ROOT / 'tableau', 'nj-work'
FOLDER = f'Data/{NAME}'
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
GREEN, AMBER, VIOLET = '#1e8f6a', '#d98324', '#9a78d8'
RAMP = ['#2c6446', '#3d8258', '#5aa572', '#8ac78d', '#c9ebb5']
HL = {'Morris': AMBER, 'Other counties': GREEN}
S, I, R, DIM, MEA = 'string', 'integer', 'real', 'dimension', 'measure'
hl = lambda c: 'Morris' if c == 'Morris' else 'Other counties'

def main():
    read = lambda n: pd.read_csv(SRC / f'{n}.csv')
    cm, sm, ca, mu, ind = (read(n) for n in ('county_monthly', 'state_monthly', 'county_annual', 'municipal_annual', 'state_industry_annual'))
    # Row 0 is the top: a discrete field sorts ascending from top to bottom, so Row stays positive
    tile = {r.County: (int(r.Col), int(r.Row)) for r in pd.read_csv(ROOT / 'assets' / 'nj_county_tile_positions.csv').itertuples()}
    assert set(tile) == set(cm.county)
    ly, lm = (int(v) for v in sm.iloc[-1][['year', 'month']]); asof = f'{MON[lm-1]} {ly}'
    # every month on the axis; the month NJDOL never estimated stays in as an empty rate, so lines can break there
    months = [(y, m) for y in range(2010, ly + 1) for m in range(1, 13) if (y, m) <= (ly, lm)]
    def series(d):
        got = {(int(a), int(b)): float(r) for a, b, r in zip(d.year, d.month, d.rate)}
        return [dict(year=y, month=m, period=round(y + (m - 1) / 12, 4), month_label=f'{MON[m-1]} {y}', rate=got.get((y, m))) for y, m in months]
    spark = [dict(county=c, col=tile[c][0], row=tile[c][1], **r) for c, d in cm.groupby('county') for r in series(d)]
    lines = [dict(area='New Jersey', **r) for r in series(sm)] + [dict(area='Morris County', **r) for r in series(cm[cm.county == 'Morris'])]
    now = cm[(cm.year == ly) & (cm.month == lm)]
    counties = [dict(county=r.county, state='New Jersey', col=tile[r.county][0], row=tile[r.county][1], rate=float(r.rate), labor_force=int(r.labor_force), employed=int(r.employed),
                     unemployed=int(r.unemployed), label=f'{r.county} {r.rate:.1f}%', highlight=hl(r.county)) for r in now.itertuples()]
    my = int(mu.year.max()); avg = ca[ca.year == my].set_index('county').rate
    muni = [dict(municipality=r.municipality, county=r.county, year=my, rate=float(r.rate), labor_force=int(r.labor_force), unemployed=int(r.unemployed), county_rate=float(avg[r.county]),
                 jitter=round((i * 0.618034) % 1, 3), highlight=hl(r.county)) for i, r in enumerate(mu[mu.year == my].itertuples())]
    iy = int(ind.year.max()); parts = ind[ind.industry != 'Total nonfarm']; piv = parts.pivot(index='industry', columns='year', values='jobs')
    order = {n: i + 1 for i, n in enumerate(piv[iy].sort_values(ascending=False).index)}
    industry = [dict(industry=r.industry, year=int(r.year), jobs=int(r.jobs), size_rank=order[r.industry]) for r in parts.itertuples()]
    change = [dict(industry=n, jobs_2019=int(r[2019]), jobs_latest=int(r[iy]), change=int(r[iy] - r[2019]), pct_change=round(float((r[iy] - r[2019]) / r[2019]), 4),
                   direction='Gain' if r[iy] >= r[2019] else 'Loss') for n, r in piv.iterrows()]

    dsC = DataSource('njcounties', f'Counties ({asof})', FOLDER, 'counties.csv', [('county',S,DIM),('state',S,DIM),('col',I,DIM),('row',I,DIM),('rate',R,MEA),('labor_force',I,MEA),('employed',I,MEA),('unemployed',I,MEA),('label',S,DIM),('highlight',S,DIM)])
    dsT = DataSource('njspark', 'County rate by month', FOLDER, 'county_trend.csv', [('county',S,DIM),('col',I,DIM),('row',I,DIM),('year',I,DIM),('month',I,DIM),('period',R,DIM),('month_label',S,DIM),('rate',R,MEA)])
    dsL = DataSource('njlines', 'State and Morris by month', FOLDER, 'state_morris.csv', [('area',S,DIM),('year',I,DIM),('month',I,DIM),('period',R,DIM),('month_label',S,DIM),('rate',R,MEA)])
    dsM = DataSource('njmuni', f'Municipalities ({my})', FOLDER, 'municipalities.csv', [('municipality',S,DIM),('county',S,DIM),('year',I,DIM),('rate',R,MEA),('labor_force',I,MEA),('unemployed',I,MEA),('county_rate',R,MEA),('jitter',R,MEA),('highlight',S,DIM)])
    dsI = DataSource('njindustry', 'Jobs by industry', FOLDER, 'industry.csv', [('industry',S,DIM),('year',I,DIM),('jobs',I,MEA),('size_rank',I,MEA)])
    dsG = DataSource('njchange', f'Job change 2019 to {iy}', FOLDER, 'industry_change.csv', [('industry',S,DIM),('jobs_2019',I,MEA),('jobs_latest',I,MEA),('change',I,MEA),('pct_change',R,MEA),('direction',S,DIM)])
    qk = lambda ds, f: f'[{ds.name}].[none:{f}:qk]'
    rates = [c['rate'] for c in counties]; span = (min(rates), max(rates))
    sheets = [
        Sheet('County tiles', dsC, rows=dsC.dim('row'), cols=dsC.dim('col'), mark='Square', color=dsC.meas('rate'), text=dsC.dim('label'), detail=(dsC.dim('county'),),
              tooltip=(dsC.meas('labor_force'), dsC.meas('employed'), dsC.meas('unemployed')), gradient=(dsC.meas('rate'), RAMP, span), labels=True,
              title=f'Unemployment rate by county, {asof}', hide_header_fields=(dsC.dim('row'), dsC.dim('col'))),
        Sheet('Tile sparklines', dsT, rows=f"{dsT.dim('row')} / {dsT.meas('rate')}", cols=f"{dsT.dim('col')} / {qk(dsT, 'period')}", mark='Line', detail=(dsT.dim('county'),),
              title=f'Monthly rate, Jan 2010 to {asof}', hide_header_fields=(dsT.dim('row'), dsT.dim('col'))),
        Sheet('State and Morris', dsL, rows=dsL.meas('rate'), cols=qk(dsL, 'period'), mark='Line', color=dsL.dim('area'), palette=(dsL.dim('area'), {'New Jersey': GREEN, 'Morris County': AMBER}),
              title='Unemployment rate, New Jersey and Morris County (not seasonally adjusted)'),
        Sheet('Labor force rank', dsC, rows=dsC.dim('county'), cols=dsC.meas('labor_force'), mark='Bar', color=dsC.meas('rate'), text=dsC.meas('rate'), tooltip=(dsC.meas('employed'), dsC.meas('unemployed')),
              gradient=(dsC.meas('rate'), RAMP, span), labels=True, sorts=((dsC.dim('county'), dsC.meas('labor_force'), 'DESC'),), title=f'Labor force by county, {asof} (color and label = rate)'),
        Sheet('Municipal strip', dsM, rows=f"{dsM.dim('county')} / {dsM.meas('jitter')}", cols=dsM.meas('rate'), mark='Circle', color=dsM.dim('highlight'), detail=(dsM.dim('municipality'),), size_fixed='0.35', opacity='80',
              tooltip=(dsM.meas('labor_force'), dsM.meas('unemployed'), dsM.meas('county_rate')), palette=(dsM.dim('highlight'), HL), sorts=((dsM.dim('county'), dsM.meas('county_rate', 'avg'), 'ASC'),),
              title=f'Every municipality by county, {my} average rate', hide_header_fields=(dsM.meas('jitter'),)),
        Sheet('Change since 2019', dsG, rows=dsG.dim('industry'), cols=dsG.meas('change'), mark='Bar', color=dsG.dim('direction'), text=dsG.meas('change'), tooltip=(dsG.meas('jobs_2019'), dsG.meas('jobs_latest'), dsG.meas('pct_change')),
              palette=(dsG.dim('direction'), {'Gain': GREEN, 'Loss': VIOLET}), labels=True, sorts=((dsG.dim('industry'), dsG.meas('change'), 'DESC'),), title=f'Change in jobs by industry, 2019 to {iy}'),
        Sheet('Jobs by industry', dsI, rows=dsI.meas('jobs'), cols=f"{dsI.dim('industry')} / {qk(dsI, 'year')}", mark='Area', color=None, sorts=((dsI.dim('industry'), dsI.meas('size_rank', 'min'), 'ASC'),),
              title=f'Annual average jobs by industry, {int(ind.year.min())} to {iy}'),
    ]
    st = sm.iloc[-1]; lo, hi = min(counties, key=lambda c: c['rate']), max(counties, key=lambda c: c['rate'])
    tot = ind[ind.industry == 'Total nonfarm'].set_index('year').jobs; added = int(tot[iy] - tot[2019])
    kpis = [(f'{st.rate:.1f}%', f'statewide unemployment, {asof}'), (f'{st.employed/1e6:.2f}M', 'residents employed'), (f'{added:+,}', f'nonfarm jobs, 2019 to {iy}'), (f"{lo['rate']:.1f}%", f"lowest: {lo['county']}"), (f"{hi['rate']:.1f}%", f"highest: {hi['county']}")]
    zones = [dict(kind='text', x=1, y=1, w=44, h=9, runs=[dict(t='New Jersey at Work\n', bold=True, size=24, color='#f3bd7a', font='Tableau Bold'),
                  dict(t=f'Source: NJ Department of Labor, Labor Market Information. Data as of {asof}. Not seasonally adjusted. Morris County in amber.', size=10, color='#a6bfae')])]
    zones += [dict(kind='text', x=46 + 10.6 * i, y=1, w=10.4, h=9, runs=[dict(t=v + '\n', bold=True, size=18, color='#a9dfb0', font='Tableau Bold'), dict(t=l, size=9, color='#a6bfae')]) for i, (v, l) in enumerate(kpis)]
    zones += [dict(kind='sheet', name=n, x=x, y=y, w=w, h=h) for n, x, y, w, h in (('County tiles', 1, 11, 24, 48), ('Tile sparklines', 26, 11, 24, 48), ('State and Morris', 51, 11, 48, 22), ('Labor force rank', 51, 34, 48, 25),
              ('Municipal strip', 1, 60, 49, 39), ('Change since 2019', 51, 60, 48, 20), ('Jobs by industry', 51, 81, 48, 18))]
    dash = Dashboard('New Jersey at Work', zones, width=1600, height=1400, bg='#0d1c14')

    csvs = {'counties.csv': counties, 'county_trend.csv': spark, 'state_morris.csv': lines, 'municipalities.csv': muni, 'industry.csv': industry, 'industry_change.csv': change}
    sources = [dsC, dsT, dsL, dsM, dsI, dsG]; files = []
    for ds in sources:
        rows = csvs[ds.filename]; cols = [c[0] for c in ds.cols]; assert list(rows[0]) == cols, (ds.filename, list(rows[0]), cols)
        p = OUT / 'Data' / NAME / ds.filename; write_csv(p, rows, cols); files.append((f'{FOLDER}/{ds.filename}', p))
    twb = OUT / f'{NAME}.twb'; twb.write_text(workbook_xml(sources, sheets, [dash]), encoding='utf-8'); ET.parse(twb)
    print(package(twb, files).name, 'ok:', len(sheets), 'sheets,', {k: len(v) for k, v in csvs.items()}, '| parses as XML')

if __name__ == '__main__': main()
