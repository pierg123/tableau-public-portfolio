"""Build the four Tableau workbooks (.twb + .twbx) from dashboards/public-data/*.json.

Run from the repo root:  python3 prep/build_twb.py
Writes tableau/<name>.twb, tableau/<name>.twbx and tableau/Data/<name>/*.csv
"""
import json, sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from twb import DataSource, Sheet, Dashboard, workbook_xml, write_csv, package

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'tableau'; OUT.mkdir(exist_ok=True)
J = lambda n: json.load(open(ROOT / 'dashboards' / 'public-data' / f'{n}.json'))
TILE = {r['State']: (int(r['Col']), int(r['Row'])) for r in __import__('csv').DictReader(open(ROOT / 'assets' / 'state_tile_positions.csv'))}
NAMES = {'AL':'Alabama','AK':'Alaska','AZ':'Arizona','AR':'Arkansas','CA':'California','CO':'Colorado','CT':'Connecticut','DE':'Delaware','DC':'District of Columbia','FL':'Florida','GA':'Georgia','HI':'Hawaii','ID':'Idaho','IL':'Illinois','IN':'Indiana','IA':'Iowa','KS':'Kansas','KY':'Kentucky','LA':'Louisiana','ME':'Maine','MD':'Maryland','MA':'Massachusetts','MI':'Michigan','MN':'Minnesota','MS':'Mississippi','MO':'Missouri','MT':'Montana','NE':'Nebraska','NV':'Nevada','NH':'New Hampshire','NJ':'New Jersey','NM':'New Mexico','NY':'New York','NC':'North Carolina','ND':'North Dakota','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania','RI':'Rhode Island','SC':'South Carolina','SD':'South Dakota','TN':'Tennessee','TX':'Texas','UT':'Utah','VT':'Vermont','VA':'Virginia','WA':'Washington','WV':'West Virginia','WI':'Wisconsin','WY':'Wyoming'}

def build(name, datasources, sheets, dashboards, csvs):
    folder = OUT / 'Data' / name
    files = []
    for fname, (rows, cols) in csvs.items():
        p = folder / fname; write_csv(p, rows, cols); files.append((f'Data/{name}/{fname}', p))
    twb = OUT / f'{name}.twb'
    twb.write_text(workbook_xml(datasources, sheets, dashboards), encoding='utf-8')
    package(twb, files)
    print(name, 'ok:', len(sheets), 'sheets')

def title_zone(title, sub, color):
    return [dict(kind='text', x=1, y=1, w=98, h=9, runs=[dict(t=title + '\n', bold=True, size=24, color=color, font='Tableau Bold'), dict(t=sub, size=11, color='#b8b8b8')])]

# ------------------------------------------------------------------ HEALTH
def health():
    D = J('health'); C, S, T = D['counties'], D['states'], D['trend']
    med = {s['st']: s['life_med'] for s in S}
    rank = {s['st']: i + 1 for i, s in enumerate(sorted(S, key=lambda s: -s['life_med']))}
    counties = [dict(st=c['st'], state=NAMES.get(c['st'], c['st']), county=c['name'], life=c['life'], income=c['income'], pop=c['pop'], obesity=c['obesity'],
                     uninsured=c['uninsured'], child_pov=c['child_pov'], state_median=med.get(c['st']), state_rank=rank.get(c['st']),
                     highlight='New Jersey' if c['st'] == 'NJ' else 'Other states') for c in C if c.get('income')]
    states = [dict(st=s['st'], state=NAMES.get(s['st'], s['st']), col=TILE[s['st']][0], row=-TILE[s['st']][1], life_med=round(s['life_med'], 1), life_min=round(s['life_min'], 1),
                   life_max=round(s['life_max'], 1), gap=round(s['life_max'] - s['life_min'], 1), best=s['best'], worst=s['worst'],
                   label=f"{s['st']}  {s['life_med']:.1f}", highlight='New Jersey' if s['st'] == 'NJ' else 'Other states') for s in S if s['st'] in TILE]
    trend = [dict(st=t['st'], col=TILE[t['st']][0], row=-TILE[t['st']][1], year=t['year'], ypll=t['ypll']) for t in T if t['st'] in TILE and t.get('ypll') is not None]
    dsC = DataSource('hcounties', 'Counties (CHR 2025)', 'Data/health', 'counties.csv',
                     [('st','string','dimension'),('state','string','dimension'),('county','string','dimension'),('life','real','measure'),('income','real','measure'),('pop','real','measure'),
                      ('obesity','real','measure'),('uninsured','real','measure'),('child_pov','real','measure'),('state_median','real','measure'),('state_rank','integer','dimension'),('highlight','string','dimension')])
    dsS = DataSource('hstates', 'States (CHR 2025)', 'Data/health', 'states.csv',
                     [('st','string','dimension'),('state','string','dimension'),('col','integer','dimension'),('row','integer','dimension'),('life_med','real','measure'),('life_min','real','measure'),
                      ('life_max','real','measure'),('gap','real','measure'),('best','string','dimension'),('worst','string','dimension'),('label','string','dimension'),('highlight','string','dimension')])
    dsT = DataSource('htrend', 'Premature death trend', 'Data/health', 'trend.csv',
                     [('st','string','dimension'),('col','integer','dimension'),('row','integer','dimension'),('year','integer','dimension'),('ypll','real','measure')])
    HL = {'New Jersey': '#e06c75', 'Other states': '#22a3b3'}
    teal = ['#163b47', '#22a3b3', '#9cf0f7']
    sheets = [
        Sheet('State tiles', dsS, rows=dsS.dim('row'), cols=dsS.dim('col'), mark='Square', color=dsS.meas('life_med'), text=dsS.dim('label'), detail=(dsS.dim('st'),),
              tooltip=(dsS.dim('state'), dsS.meas('life_min'), dsS.meas('life_max'), dsS.dim('best'), dsS.dim('worst')), gradient=(dsS.meas('life_med'), teal, (min(s['life_med'] for s in states), max(s['life_med'] for s in states))), labels=True,
              title='Median county life expectancy by state', hide_header_fields=(dsS.dim('row'), dsS.dim('col'))),
        Sheet('Tile sparklines', dsT, rows=f"{dsT.dim('row')} / {dsT.meas('ypll')}", cols=f"{dsT.dim('col')} / [{dsT.name}].[none:year:qk]", mark='Line', detail=(dsT.dim('st'),),
              tooltip=(dsT.dim('year'),), title='Years of potential life lost before 75 per 100k, 1999-2022', hide_header_fields=(dsT.dim('row'), dsT.dim('col'))),
        Sheet('County strip', dsC, rows=dsC.dim('st'), cols=dsC.meas('life'), mark='Circle', color=dsC.dim('highlight'), detail=(dsC.dim('county'),), size_fixed='0.35', opacity='70',
              tooltip=(dsC.dim('state'), dsC.meas('income'), dsC.meas('pop'), dsC.meas('obesity')), palette=(dsC.dim('highlight'), HL),
              sorts=((dsC.dim('st'), dsC.meas('state_median', 'avg'), 'DESC'),), title='Every county, lined up by state'),
        Sheet('Income scatter', dsC, rows=dsC.meas('life'), cols=dsC.meas('income'), mark='Circle', color=dsC.dim('highlight'), size=dsC.meas('pop'), detail=(dsC.dim('county'), dsC.dim('st')),
              tooltip=(dsC.meas('obesity'), dsC.meas('uninsured'), dsC.meas('child_pov')), palette=(dsC.dim('highlight'), HL), opacity='75', title='Median household income vs life expectancy'),
        Sheet('State gap', dsS, rows=dsS.dim('st'), cols=dsS.meas('life_min'), mark='Gantt', size=dsS.meas('gap'), color=dsS.dim('highlight'), palette=(dsS.dim('highlight'), HL),
              tooltip=(dsS.dim('best'), dsS.dim('worst'), dsS.meas('life_max')), sorts=((dsS.dim('st'), dsS.meas('gap'), 'DESC'),), title='Gap between best and worst county'),
    ]
    dash = Dashboard('The County Line', title_zone('The County Line', 'County Health Rankings 2025. Tile color = median county life expectancy; the line in each tile is premature death 1999-2022. NJ in coral everywhere.', '#5fd3e0') + [
        dict(kind='sheet', name='State tiles', x=1, y=11, w=48, h=44), dict(kind='sheet', name='Tile sparklines', x=50, y=11, w=49, h=44),
        dict(kind='sheet', name='County strip', x=1, y=56, w=32, h=43), dict(kind='sheet', name='Income scatter', x=34, y=56, w=33, h=43), dict(kind='sheet', name='State gap', x=68, y=56, w=31, h=43)],
        width=1600, height=1000, bg='#121a1f')
    build('health', [dsC, dsS, dsT], sheets, [dash], {'counties.csv': (counties, list(counties[0].keys())), 'states.csv': (states, list(states[0].keys())), 'trend.csv': (trend, list(trend[0].keys()))})

# ------------------------------------------------------------------ STEAM
def steam():
    D = J('steam'); GEN = ['Action', 'Indie', 'Casual', 'Adventure', 'Simulation']
    g6 = lambda g: g if g in GEN else 'Other'
    stream = {}
    for r in D['stream']:
        if r['year'] <= 2025: k = (r['year'], g6(r['g8'])); stream[k] = stream.get(k, 0) + r['n']
    stream_rows = [dict(year=y, genre=g, releases=n) for (y, g), n in sorted(stream.items())]
    hits = [dict(name=h['name'].replace('™', '').replace('®', ''), genre=g6(h['g8']), owners=h['owners'], positive=h['pos_ratio'] or 0, year=h['year'], price=h['price'] or 0, reviews=h['reviews']) for h in D['hits']]
    season = {}
    for r in D['season']:
        if 2014 <= r['year'] <= 2025: season.setdefault(r['year'], {})[r['month']] = r['n']
    MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
    season_rows = [dict(year=y, month=m, month_name=MON[m-1], releases=season[y].get(m, 0), share=season[y].get(m, 0) / sum(season[y].values())) for y in sorted(season) for m in range(1, 13)]
    PB = ['Free','<$5','$5–10','$10–20','$20–40','$40–60','$60+']; RB = ['95%+','90–95','80–90','70–80','60–70','50–60','<50%']
    heat_rows = [dict(price_band=h['price_band'], price_order=PB.index(h['price_band']), rating=h['rating_bucket'], rating_order=RB.index(h['rating_bucket']), games=h['n'], median_playtime_hours=round((h['play'] or 0)/60, 1)) for h in D['heat'] if h['price_band'] in PB and h['rating_bucket'] in RB]
    TB = ['0','1–9','10–99','100–999','1k–10k','10k+']; tail = {}
    for r in D['tail']:
        if 2010 <= r['year'] <= 2025: tail.setdefault(r['year'], {})[r['review_band']] = r['n']
    tail_rows = [dict(year=y, review_band=b, band_order=TB.index(b), games=tail[y].get(b, 0), share=tail[y].get(b, 0) / sum(tail[y].values())) for y in sorted(tail) for b in TB]
    dsS = DataSource('sstream', 'Releases by genre', 'Data/steam', 'stream.csv', [('year','integer','dimension'),('genre','string','dimension'),('releases','integer','measure')])
    dsH = DataSource('shits', 'Most-owned games', 'Data/steam', 'hits.csv', [('name','string','dimension'),('genre','string','dimension'),('owners','real','measure'),('positive','real','measure'),('year','integer','dimension'),('price','real','measure'),('reviews','integer','measure')])
    dsM = DataSource('sseason', 'Release calendar', 'Data/steam', 'season.csv', [('year','integer','dimension'),('month','integer','dimension'),('month_name','string','dimension'),('releases','integer','measure'),('share','real','measure')])
    dsP = DataSource('sheat', 'Price vs reception', 'Data/steam', 'heat.csv', [('price_band','string','dimension'),('price_order','integer','dimension'),('rating','string','dimension'),('rating_order','integer','dimension'),('games','integer','measure'),('median_playtime_hours','real','measure')])
    dsT = DataSource('stail', 'Long tail', 'Data/steam', 'tail.csv', [('year','integer','dimension'),('review_band','string','dimension'),('band_order','integer','dimension'),('games','integer','measure'),('share','real','measure')])
    GC = {'Action':'#a66ef5','Indie':'#1fb886','Casual':'#e8782a','Adventure':'#3d8ee6','Simulation':'#e05a9c','Other':'#5a5470'}
    TC = dict(zip(TB, ['#2a2340','#453a68','#67529a','#8b6fc9','#b093ee','#d9c6ff']))
    violet = ['#241c3a', '#a66ef5', '#f1e6ff']
    sheets = [
        Sheet('Releases by genre', dsS, rows=dsS.meas('releases'), cols=f"[{dsS.name}].[none:year:qk]", mark='Area', color=dsS.dim('genre'), palette=(dsS.dim('genre'), GC), title='Steam releases per year by first-listed genre, 2006-2025'),
        Sheet('Constellation of hits', dsH, mark='Circle', size=dsH.meas('owners'), color=dsH.dim('genre'), text=dsH.dim('name'), detail=(dsH.dim('name'),), tooltip=(dsH.meas('positive'), dsH.meas('reviews'), dsH.meas('price'), dsH.dim('year')),
              palette=(dsH.dim('genre'), GC), labels=True, title='The 120 most-owned games, area = estimated owners'),
        Sheet('Release calendar', dsM, rows=dsM.dim('year'), cols=dsM.dim('month'), mark='Square', color=dsM.meas('share'), text=dsM.meas('releases'), tooltip=(dsM.dim('month_name'),), gradient=(dsM.meas('share'), violet, (0.03, max(r['share'] for r in season_rows))), labels=True,
              sorts=((dsM.dim('year'), dsM.meas('year', 'min'), 'DESC'),), title='Share of each year\'s releases by month'),
        Sheet('Price vs reception', dsP, rows=dsP.dim('rating'), cols=dsP.dim('price_band'), mark='Square', color=dsP.meas('games'), text=dsP.meas('games'), tooltip=(dsP.meas('median_playtime_hours'),), gradient=(dsP.meas('games'), violet, (0, max(r['games'] for r in heat_rows))), labels=True,
              sorts=((dsP.dim('rating'), dsP.meas('rating_order', 'min'), 'ASC'), (dsP.dim('price_band'), dsP.meas('price_order', 'min'), 'ASC')), title='Games with 50+ reviews: price band vs share of positive reviews'),
        Sheet('Long tail', dsT, rows=dsT.meas('share'), cols=f"[{dsT.name}].[none:year:qk]", mark='Area', color=dsT.dim('review_band'), palette=(dsT.dim('review_band'), TC), tooltip=(dsT.meas('games'),),
              fixed_axes=((dsT.meas('share'), 0, 1, 'rows'),), sorts=((dsT.dim('review_band'), dsT.meas('band_order', 'min'), 'ASC'),), title='Share of each year\'s releases by lifetime review count'),
    ]
    dash = Dashboard('The Steam Flood', title_zone('The Steam Flood', 'Steam Games Dataset (Fronkon Games, CC BY 4.0). 148,520 games listed 2006-2026; playtests, demos and soundtracks removed.', '#c9a8ff') + [
        dict(kind='sheet', name='Releases by genre', x=1, y=11, w=98, h=30), dict(kind='sheet', name='Constellation of hits', x=1, y=42, w=49, h=57),
        dict(kind='sheet', name='Release calendar', x=51, y=42, w=48, h=28), dict(kind='sheet', name='Price vs reception', x=51, y=71, w=24, h=28), dict(kind='sheet', name='Long tail', x=76, y=71, w=23, h=28)],
        width=1600, height=1000, bg='#0e0b14')
    build('steam', [dsS, dsH, dsM, dsP, dsT], sheets, [dash], {'stream.csv': (stream_rows, list(stream_rows[0])), 'hits.csv': (hits, list(hits[0])), 'season.csv': (season_rows, list(season_rows[0])),
                                                            'heat.csv': (heat_rows, list(heat_rows[0])), 'tail.csv': (tail_rows, list(tail_rows[0]))})

# ------------------------------------------------------------------ CLIMB
def climb():
    D = J('climb')
    pyr = [dict(grade=('5.15' if r['yds_i'] >= 15 else f"5.{r['yds_i']}"), grade_num=r['yds_i'], type=r['type1'], routes=r['routes'], signed=(-r['routes'] if r['type1'] == 'trad' else r['routes'])) for r in D['pyramid']]
    states = [dict(st=s['st'], state=NAMES.get(s['st'], s['st']), col=TILE[s['st']][0], row=-TILE[s['st']][1], routes=s['routes'], sport=s['sport'], trad=s['trad'], boulder=s['boulder'],
                   sport_share=round(s['sport'] / max(1, s['sport'] + s['trad']), 3), climbers=s['users'], stars=round(s['stars'], 2)) for s in D['states'] if s['st'] in TILE]
    rid = {}
    for r in D['ridge']: rid.setdefault(r['band'], {})[r['sbin']] = r['n']
    ridge = [dict(grade=f"5.{b}" + ('+' if b == 14 else ''), grade_num=b, stars=sb, routes=n, share=n / sum(rid[b].values())) for b in sorted(rid) for sb, n in sorted(rid[b].items())]
    top = D['meta']['top_states']; matrix = []
    for c in D['chord']:
        matrix.append(dict(state_a=c['a'], state_b=c['b'], climbers=c['users'])); matrix.append(dict(state_a=c['b'], state_b=c['a'], climbers=c['users']))
    classics = [dict(route=c['name'], st=c['st'], grade=c['grade'], grade_num=c['yds'], type=c['type1'], votes=c['votes'], stars=round(c['stars'], 2), weighted=round(c['bayes'], 3)) for c in D['classics'] if c['yds'] is not None]
    dsP = DataSource('cpyr', 'Grade pyramid', 'Data/climb', 'pyramid.csv', [('grade','string','dimension'),('grade_num','integer','dimension'),('type','string','dimension'),('routes','integer','measure'),('signed','integer','measure')])
    dsS = DataSource('cstates', 'States', 'Data/climb', 'states.csv', [('st','string','dimension'),('state','string','dimension'),('col','integer','dimension'),('row','integer','dimension'),('routes','integer','measure'),('sport','integer','measure'),('trad','integer','measure'),('boulder','integer','measure'),('sport_share','real','measure'),('climbers','integer','measure'),('stars','real','measure')])
    dsR = DataSource('cridge', 'Stars by grade', 'Data/climb', 'ridge.csv', [('grade','string','dimension'),('grade_num','integer','dimension'),('stars','real','dimension'),('routes','integer','measure'),('share','real','measure')])
    dsM = DataSource('cmatrix', 'Shared climbers', 'Data/climb', 'matrix.csv', [('state_a','string','dimension'),('state_b','string','dimension'),('climbers','integer','measure')])
    dsC = DataSource('cclassics', 'Classics', 'Data/climb', 'classics.csv', [('route','string','dimension'),('st','string','dimension'),('grade','string','dimension'),('grade_num','real','measure'),('type','string','dimension'),('votes','integer','measure'),('stars','real','measure'),('weighted','real','measure')])
    TC = {'sport':'#df7a2c','trad':'#3b9ad6','boulder':'#78a52e','tr':'#c86ab9','alpine':'#b89a1e','other':'#8a7a66'}
    sheets = [
        Sheet('Grade pyramid', dsP, rows=dsP.dim('grade'), cols=dsP.meas('signed'), mark='Bar', color=dsP.dim('type'), text=dsP.meas('routes'), palette=(dsP.dim('type'), TC), labels=True,
              sorts=((dsP.dim('grade'), dsP.meas('grade_num', 'min'), 'DESC'),), title='Trad routes to the left, sport routes to the right, by YDS grade'),
        Sheet('Sport or trad state', dsS, rows=dsS.dim('row'), cols=dsS.dim('col'), mark='Square', color=dsS.meas('sport_share'), size=dsS.meas('routes'), text=dsS.dim('st'), detail=(dsS.dim('state'),),
              tooltip=(dsS.meas('sport'), dsS.meas('trad'), dsS.meas('boulder'), dsS.meas('climbers')), gradient=(dsS.meas('sport_share'), ['#3b9ad6', '#5a5048', '#df7a2c'], (0, 1)), labels=True,
              title='Share of routes that are sport (orange) vs trad (blue); size = routes', hide_header_fields=(dsS.dim('row'), dsS.dim('col'))),
        Sheet('Stars by grade', dsR, rows=f"{dsR.dim('grade')} / {dsR.meas('share')}", cols=f"[{dsR.name}].[none:stars:qk]", mark='Area', tooltip=(dsR.meas('routes'),),
              sorts=((dsR.dim('grade'), dsR.meas('grade_num', 'min'), 'ASC'),), title='Distribution of average stars (0-4) at each grade'),
        Sheet('Shared climbers', dsM, rows=dsM.dim('state_a'), cols=dsM.dim('state_b'), mark='Square', color=dsM.meas('climbers'), text=dsM.meas('climbers'), gradient=(dsM.meas('climbers'), ['#2c231a', '#df7a2c', '#f7c58f'], (0, max(m['climbers'] for m in matrix))), labels=True,
              title='Climbers who rated routes in both states (top 10 states)'),
        Sheet('The classics', dsC, rows=dsC.meas('weighted'), cols=dsC.meas('grade_num'), mark='Circle', color=dsC.dim('type'), size=dsC.meas('votes'), detail=(dsC.dim('route'), dsC.dim('st')),
              tooltip=(dsC.dim('grade'), dsC.meas('stars')), palette=(dsC.dim('type'), TC), opacity='85', title='Routes with 30+ votes by Bayesian-weighted stars; size = votes'),
    ]
    dash = Dashboard('Vertical America', title_zone('Vertical America', 'OpenBeta climbing data (CC0): 1.9M ratings on 100k routes by 54k climbers. Sport = orange, trad = blue.', '#f0a05a') + [
        dict(kind='sheet', name='Grade pyramid', x=1, y=11, w=40, h=44), dict(kind='sheet', name='Sport or trad state', x=42, y=11, w=57, h=44),
        dict(kind='sheet', name='Stars by grade', x=1, y=56, w=30, h=43), dict(kind='sheet', name='Shared climbers', x=32, y=56, w=30, h=43), dict(kind='sheet', name='The classics', x=63, y=56, w=36, h=43)],
        width=1600, height=1000, bg='#1c1510')
    build('climb', [dsP, dsS, dsR, dsM, dsC], sheets, [dash], {'pyramid.csv': (pyr, list(pyr[0])), 'states.csv': (states, list(states[0])), 'ridge.csv': (ridge, list(ridge[0])), 'matrix.csv': (matrix, list(matrix[0])), 'classics.csv': (classics, list(classics[0]))})

# ------------------------------------------------------------------ ECON
def econ():
    D = J('econ'); latest = D['meta']['years'][1]
    clean = lambda n: n.replace('Russian Federation', 'Russia').replace('Korea, Rep.', 'South Korea').replace('Iran, Islamic Rep.', 'Iran')
    race = [dict(year=r['year'], economy=clean(r['name']), rank=r['rank'], gdp=r['gdp'], gdp_trillions=round(r['gdp'] / 1e12, 3), region=r['region']) for r in D['race']]
    gl = {b['code']: b['gdp'] for b in D['bubble'] if b['year'] == latest}
    order = {}
    for s in D['stripes']: order.setdefault(s['code'], gl.get(s['code'], 0))
    rank = {c: i + 1 for i, c in enumerate(sorted(order, key=lambda c: -order[c]))}
    stripes = [dict(economy=clean(s['name']), year=s['year'], growth=s['growth'], size_rank=rank[s['code']]) for s in D['stripes']]
    reg = {}
    for r in D['regions']: reg.setdefault(r['year'], {})[r['region']] = r['gdp']
    regions = [dict(year=y, region=rg, gdp=v, share=v / sum(reg[y].values())) for y in sorted(reg) for rg, v in reg[y].items()]
    china = [dict(year=c['year'], ratio=c['ratio']) for c in D['china_us']]
    bubble = [dict(year=b['year'], economy=clean(b['name']), region=b['region'], population=b['pop'], gdp=b['gdp'], gdp_per_person=round(b['gdp_pc'], 1),
                   log_population=round(math.log10(b['pop']), 4), log_gdp_per_person=round(math.log10(b['gdp_pc']), 4)) for b in D['bubble'] if b['gdp_pc'] and b['gdp_pc'] > 60 and b['pop'] > 2e4]
    dsR = DataSource('erace', 'GDP race', 'Data/econ', 'race.csv', [('year','integer','dimension'),('economy','string','dimension'),('rank','integer','dimension'),('gdp','real','measure'),('gdp_trillions','real','measure'),('region','string','dimension')])
    dsS = DataSource('estripes', 'Growth stripes', 'Data/econ', 'stripes.csv', [('economy','string','dimension'),('year','integer','dimension'),('growth','real','measure'),('size_rank','integer','dimension')])
    dsG = DataSource('eregions', 'Continent share', 'Data/econ', 'regions.csv', [('year','integer','dimension'),('region','string','dimension'),('gdp','real','measure'),('share','real','measure')])
    dsC = DataSource('echina', 'China vs US', 'Data/econ', 'china_us.csv', [('year','integer','dimension'),('ratio','real','measure')])
    dsB = DataSource('ebubble', 'Gapminder', 'Data/econ', 'bubble.csv', [('year','integer','dimension'),('economy','string','dimension'),('region','string','dimension'),('population','real','measure'),('gdp','real','measure'),('gdp_per_person','real','measure'),('log_population','real','measure'),('log_gdp_per_person','real','measure')])
    RC = {'Africa':'#c98d22','Americas':'#4f9ee8','Asia':'#e25d5a','Europe':'#9b7fe8','Oceania':'#1fae8f'}
    sheets = [
        Sheet('GDP race', dsR, rows=dsR.dim('rank'), cols=dsR.meas('gdp_trillions'), mark='Bar', color=dsR.dim('region'), text=dsR.dim('economy'), detail=(dsR.dim('economy'),), pages=dsR.dim('year'),
              palette=(dsR.dim('region'), RC), labels=True, title='The fifteen largest economies, current US$ trillions (use the page control to play)'),
        Sheet('Growth stripes', dsS, rows=dsS.dim('economy'), cols=dsS.dim('year'), mark='Square', color=dsS.meas('growth'), gradient=(dsS.meas('growth'), ['#4f9ee8', '#2a3b52', '#e25d5a'], (-0.25, 0.25)),
              sorts=((dsS.dim('economy'), dsS.meas('size_rank', 'min'), 'ASC'),), title='Nominal GDP growth per year: red = growth, blue = contraction', hide_header_fields=(dsS.dim('year'),)),
        Sheet('Continent share', dsG, rows=dsG.meas('share'), cols=f"[{dsG.name}].[none:year:qk]", mark='Area', color=dsG.dim('region'), palette=(dsG.dim('region'), RC), tooltip=(dsG.meas('gdp'),),
              fixed_axes=((dsG.meas('share'), 0, 1, 'rows'),), title='Share of world GDP by continent, 1960-' + str(latest)),
        Sheet('China vs US', dsC, rows=dsC.meas('ratio'), cols=f"[{dsC.name}].[none:year:qk]", mark='Line', title='China\'s GDP as a share of United States GDP'),
        Sheet('Gapminder', dsB, rows=dsB.meas('log_gdp_per_person'), cols=dsB.meas('log_population'), mark='Circle', color=dsB.dim('region'), size=dsB.meas('gdp'), detail=(dsB.dim('economy'),), pages=dsB.dim('year'),
              tooltip=(dsB.meas('population'), dsB.meas('gdp_per_person')), palette=(dsB.dim('region'), RC), opacity='80', title='log10 GDP per person vs log10 population, bubble = GDP (page control = year)'),
    ]
    dash = Dashboard('The Long Game', title_zone('The Long Game', 'World Bank WDI via DataHub (CC BY 4.0). GDP in current US dollars, 212 economies, 1960-' + str(latest) + '. The race and the bubbles animate from the Year page control.', '#f0c45a') + [
        dict(kind='sheet', name='GDP race', x=1, y=11, w=49, h=44), dict(kind='sheet', name='Growth stripes', x=51, y=11, w=48, h=44),
        dict(kind='sheet', name='Continent share', x=1, y=56, w=30, h=43), dict(kind='sheet', name='China vs US', x=32, y=56, w=22, h=43), dict(kind='sheet', name='Gapminder', x=55, y=56, w=44, h=43)],
        width=1600, height=1000, bg='#0f1626')
    build('econ', [dsR, dsS, dsG, dsC, dsB], sheets, [dash], {'race.csv': (race, list(race[0])), 'stripes.csv': (stripes, list(stripes[0])), 'regions.csv': (regions, list(regions[0])), 'china_us.csv': (china, list(china[0])), 'bubble.csv': (bubble, list(bubble[0]))})

if __name__ == '__main__':
    health(); steam(); climb(); econ()
