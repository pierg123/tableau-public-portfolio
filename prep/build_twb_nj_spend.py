"""Build tableau/nj-spend.twb + .twbx from data/public/nj-spend/*.csv (run prep/prep_nj_spend.py first).

Run from the repo root:  python3 prep/build_twb_nj_spend.py
Writes tableau/nj-spend.twb, tableau/nj-spend.twbx and tableau/Data/nj-spend/*.csv
"""
import csv, json, math, pathlib, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from twb import DataSource, Sheet, Dashboard, workbook_xml, write_csv, package

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT, NAME = ROOT / 'data/public/nj-spend', ROOT / 'tableau', 'nj-spend'
FOLDER = f'Data/{NAME}'
META = json.load(open(ROOT / 'dashboards/public-data/nj-spend.json', encoding='utf-8'))['meta']
Y = META['latest']; FY = f'FY{Y}'
read = lambda n: list(csv.DictReader(open(SRC / n, encoding='utf-8')))
cash = lambda v: f'${v/1e9:.2f}B' if v >= 1e9 else f'${v/1e6:.0f}M'

AC = {'Human Services':'#cf8058','Children and Families':'#9a86ee','Treasury':'#dd6688','Transportation':'#4a9be0','Inter-Departmental Accounts':'#86a83a',
      'Law and Public Safety':'#3fa7c4','Corrections':'#b8982a','Judiciary':'#3aa98a','Other':'#6f7f94'}
COPPER = ['#7d5544', '#a96f53', '#d98d65', '#f8d5b8']

def main():
    # ---- rows
    status = {r['fiscal_year']: r['status'] for r in read('year_status.csv')}
    sums = {}
    for r in read('agency_year.csv'):
        if status[r['fiscal_year']] != 'complete': continue      # a partial newest year would draw as a fall
        k = (int(r['fiscal_year']), r['agency'] if r['agency'] in AC else 'Other'); sums[k] = sums.get(k, 0) + float(r['amount'])
    tot = {}
    for (y, _), v in sums.items(): tot[y] = tot.get(y, 0) + v
    area = [dict(fiscal_year=y, agency_group=g, amount=round(v, 2), share=round(v / tot[y], 6)) for (y, g), v in sorted(sums.items())]
    sectors = [dict(sector=r['sector'], amount=float(r['amount'])) for r in read('sector_year.csv') if int(r['fiscal_year']) == Y and float(r['amount']) > 0]
    top = [r for r in read('top_vendors_year.csv') if Y - 9 <= int(r['fiscal_year']) <= Y and int(r['rank']) <= 15]
    lead = next(r['vendor_label'] for r in top if int(r['fiscal_year']) == Y and r['rank'] == '1')
    bump = [dict(fiscal_year=int(r['fiscal_year']), vendor=r['vendor_label'], rank=int(r['rank']), rank_down=-int(r['rank']), amount=float(r['amount']), highlight=f'{FY} leader' if r['vendor_label'] == lead else 'Other vendors') for r in top]
    conc = [dict(agency=r['agency'], total=float(r['total']), top10_share=float(r['top10_share']), vendor_count=int(r['vendor_count']), top_vendor=r['top_vendor']) for r in read('vendor_concentration.csv') if float(r['total']) >= 1e6]
    size = {s['sector']: s['amount'] for s in sectors}; big = {c['agency']: c['total'] for c in conc}
    keep = sorted(size, key=lambda s: -size[s])[:31]
    grid = [dict(agency=r['agency'], sector=r['sector'], amount=float(r['amount']), log_amount=round(math.log10(max(1000, float(r['amount']))), 4), millions=round(float(r['amount']) / 1e6, 1), agency_total=big[r['agency']], sector_total=size[r['sector']])
            for r in read('agency_sector_latest.csv') if r['agency'] in big and r['sector'] in keep and float(r['amount']) > 0]
    vendors = [dict(vendor=r['vendor_label'], agency=r['agency'], sector=r['sector'], amount=float(r['amount'])) for r in read('vendors_latest.csv')]

    # ---- data sources
    S, D, M = 'string', 'dimension', 'measure'
    dsA = DataSource('njarea', 'Agency by year', FOLDER, 'agency_year.csv', [('fiscal_year','integer',D),('agency_group',S,D),('amount','real',M),('share','real',M)])
    dsS = DataSource('njsector', f'Sectors {FY}', FOLDER, 'sectors_latest.csv', [('sector',S,D),('amount','real',M)])
    dsB = DataSource('njbump', 'Top vendors by year', FOLDER, 'top_vendors.csv', [('fiscal_year','integer',D),('vendor',S,D),('rank','integer',M),('rank_down','integer',M),('amount','real',M),('highlight',S,D)])
    dsC = DataSource('njconc', f'Vendor concentration {FY}', FOLDER, 'vendor_concentration.csv', [('agency',S,D),('total','real',M),('top10_share','real',M),('vendor_count','integer',M),('top_vendor',S,D)])
    dsG = DataSource('njgrid', f'Agency by sector {FY}', FOLDER, 'agency_sector.csv', [('agency',S,D),('sector',S,D),('amount','real',M),('log_amount','real',M),('millions','real',M),('agency_total','real',M),('sector_total','real',M)])
    dsV = DataSource('njvendors', f'Vendors {FY}', FOLDER, 'vendors_latest.csv', [('vendor',S,D),('agency',S,D),('sector',S,D),('amount','real',M)])
    year = lambda ds: f'[{ds.name}].[none:fiscal_year:qk]'
    HL = {f'{FY} leader': '#cf8058', 'Other vendors': '#74869c'}
    span = f'FY{area[0]["fiscal_year"]} to {FY}'

    # ---- sheets
    sheets = [
        Sheet('Purchasing by agency', dsA, rows=dsA.meas('amount'), cols=year(dsA), mark='Area', color=dsA.dim('agency_group'), palette=(dsA.dim('agency_group'), AC), tooltip=(dsA.meas('share'),),
              title=f'Purchasing by agency and fiscal year, {span}'),
        Sheet('Agency share', dsA, rows=dsA.meas('share'), cols=year(dsA), mark='Area', color=dsA.dim('agency_group'), palette=(dsA.dim('agency_group'), AC), tooltip=(dsA.meas('amount'),),
              fixed_axes=((dsA.meas('share'), 0, 1, 'rows'),), title=f'Share of each year by agency, {span}'),
        Sheet('Sector treemap', dsS, mark='Square', size=dsS.meas('amount'), color=dsS.meas('amount'), text=dsS.dim('sector'), detail=(dsS.dim('sector'),), labels=True,
              gradient=(dsS.meas('amount'), COPPER[:3], (0, max(s['amount'] for s in sectors))), title=f'What the money buys, {FY}: area = purchasing'),
        Sheet('Top vendors bump', dsB, rows=dsB.meas('rank_down'), cols=year(dsB), mark='Line', color=dsB.dim('highlight'), detail=(dsB.dim('vendor'),), text=dsB.dim('vendor'), tooltip=(dsB.meas('rank'), dsB.meas('amount')),
              palette=(dsB.dim('highlight'), HL), fixed_axes=((dsB.meas('rank_down'), -15.5, -0.5, 'rows'),), title=f'Top fifteen vendors by rank, FY{Y-9} to {FY}'),
        Sheet('Vendor concentration', dsC, rows=dsC.dim('agency'), cols=dsC.meas('top10_share'), mark='Circle', size=dsC.meas('total'), color=dsC.meas('top10_share'), gradient=(dsC.meas('top10_share'), ['#cf8058', '#cf8058'], (0, 1)),
              text=dsC.meas('top10_share'), labels=True, tooltip=(dsC.meas('vendor_count'), dsC.dim('top_vendor')), fixed_axes=((dsC.meas('top10_share'), 0, 1.05, 'cols'),),
              sorts=((dsC.dim('agency'), dsC.meas('top10_share'), 'DESC'),), title=f'Share of {FY} purchasing that went to ten vendors; size = agency total'),
        Sheet('Agency by sector', dsG, rows=dsG.dim('sector'), cols=dsG.dim('agency'), mark='Square', color=dsG.meas('log_amount'), text=dsG.meas('millions'), tooltip=(dsG.meas('amount'),), labels=True, gradient=(dsG.meas('log_amount'), COPPER, (3, 9)),
              sorts=((dsG.dim('sector'), dsG.meas('sector_total', 'max'), 'DESC'), (dsG.dim('agency'), dsG.meas('agency_total', 'max'), 'DESC')), title=f'Which agency buys what, {FY}, $ millions, log color'),
        Sheet('Vendor lookup', dsV, rows=f"({dsV.dim('vendor')} / ({dsV.dim('agency')} / {dsV.dim('sector')}))", mark='Text', text=dsV.meas('amount'), sorts=((dsV.dim('vendor'), dsV.meas('amount'), 'DESC'),),
              title=f'Vendor lookup, {FY}, lines of ${META["min_row"]:,} or more'),
    ]

    # ---- dashboard
    txt = lambda x, y, w, h, *runs: dict(kind='text', x=x, y=y, w=w, h=h, runs=list(runs))
    kpi = lambda x, v, l: txt(x, 1, 12, 9, dict(t=v + '\n', bold=True, size=16, color='#f0b08c', font='Tableau Bold'), dict(t=l, size=9, color='#b4c0cf'))
    left = [y for y, v in status.items() if v != 'complete']
    note = f'Single-year charts use {FY}, the latest complete year.' + (f' FY{left[0]} looks partial and is left out.' if left else '')
    zones = [txt(1, 1, 49, 9, dict(t='Who New Jersey Pays\n', bold=True, size=24, color='#f0b08c', font='Tableau Bold'), dict(t=f"data.nj.gov/d/{META['dataset']}, NJ Division of Purchase and Property, as of {META['as_of']}. {note}", size=10, color='#b4c0cf')),
             kpi(51, cash(META['total']), f'total purchasing, {FY}'), kpi(63, f"{META['vendors']:,}", 'vendors with purchasing'), kpi(75, META['top_agency'], f"largest agency, {cash(META['top_agency_amount'])}"), kpi(87, META['top_vendor'], f"largest vendor, {cash(META['top_vendor_amount'])}"),
             dict(kind='sheet', name='Purchasing by agency', x=1, y=11, w=49, h=27), dict(kind='sheet', name='Agency share', x=51, y=11, w=48, h=27),
             dict(kind='sheet', name='Sector treemap', x=1, y=39, w=32, h=27), dict(kind='sheet', name='Vendor concentration', x=34, y=39, w=28, h=27), dict(kind='sheet', name='Top vendors bump', x=63, y=39, w=36, h=27),
             dict(kind='sheet', name='Agency by sector', x=1, y=67, w=61, h=32), dict(kind='sheet', name='Vendor lookup', x=63, y=67, w=36, h=32)]
    dash = Dashboard('Who New Jersey Pays', zones, width=1600, height=1400, bg='#1d2632')

    # ---- write
    files = []
    for fn, rows in {'agency_year.csv': area, 'sectors_latest.csv': sectors, 'top_vendors.csv': bump, 'vendor_concentration.csv': conc, 'agency_sector.csv': grid, 'vendors_latest.csv': vendors}.items():
        p = OUT / FOLDER / fn; write_csv(p, rows, list(rows[0])); files.append((f'{FOLDER}/{fn}', p)); print(f'{fn:28}{len(rows):>7,} rows')
    twb = OUT / f'{NAME}.twb'; twb.write_text(workbook_xml([dsA, dsS, dsB, dsC, dsG, dsV], sheets, [dash]), encoding='utf-8')
    ET.parse(twb)      # fails loudly if the workbook is not well-formed
    print(package(twb, files).relative_to(ROOT), 'ok:', len(sheets), 'sheets')

if __name__ == '__main__': main()
