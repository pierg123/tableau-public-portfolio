"""Build the JSON the four inspiration dashboards read, from the Decimation Cup 3 extract.

Run from the repo root:  python3 prep/build_data.py
Reads  data/decimation-cup-3/*.csv  (exported from the .twbx hyper extract by prep/export_hyper.py)
Writes dashboards/dc3.json
"""
import json, re
from collections import defaultdict, Counter
import pandas as pd

SRC = 'data/decimation-cup-3'
OUT = 'dashboards/dc3.json'

# Player names are typed inconsistently across the sheets. One canonical name each.
ALIAS = {
    'Baggy': 'Baggypants', 'lelegion.baggypants': 'Baggypants',
    'Jugger42': 'JuGGer42', 'Dumbcube': 'dumbcube', 'FJ5589': 'fj5589',
    'Crystella/Siilf': 'Crystella', 'Greatestwarlord': 'GreatestWarlord',
}
def canon(x):
    if not isinstance(x, str): return x
    x = x.strip()
    return ALIAS.get(x, x)

m = pd.read_csv(f'{SRC}/matches.csv')
r = pd.read_csv(f'{SRC}/record.csv')
p = pd.read_csv(f'{SRC}/players.csv')
civs = pd.read_csv(f'{SRC}/civs.csv')
maps = pd.read_csv(f'{SRC}/maps.csv')
legions = pd.read_csv(f'{SRC}/legions.csv')

for c in ['Player A', 'Player B', 'Winner']: m[c] = m[c].map(canon)
for c in ['Player', 'Opponent', 'Winner']: r[c] = r[c].map(canon)
p['Player'] = p['Player'].map(canon)

m = m[m['Winner'].notna()].copy()               # three unplayed Grand Finals rows
m['Loser'] = m.apply(lambda x: x['Player B'] if x['Winner'] == x['Player A'] else x['Player A'], axis=1)
m['Stage'] = m['Group'].map(lambda g: 'Grand Finals' if g == 'Grand Finals' else ('Top 8' if g == 'Top8' else 'Groups'))
m['Known civ'] = m['Winner civ'].notna() & (m['Winner civ'] != '-')

# ---- players: country, legion, group, seed order, record
country = dict(zip(p['Player'], p['Country'].fillna('-')))
legion = dict(zip(p['Player'], p['Legion'].fillna('')))
elo = dict(zip(p['Player'], p['ELO']))
group_of = {}
for _, row in m[m['Group'].isin(list('ABCDE'))].iterrows():
    group_of.setdefault(row['Player A'], row['Group']); group_of.setdefault(row['Player B'], row['Group'])
players = sorted(set(m['Player A']) | set(m['Player B']))
wins = Counter(m['Winner']); losses = Counter(m['Loser'])
top8 = set(m[m['Group'] == 'Top8']['Player A']) | set(m[m['Group'] == 'Top8']['Player B'])
gf = set(m[m['Group'] == 'Grand Finals']['Player A']) | set(m[m['Group'] == 'Grand Finals']['Player B'])
champion = Counter(m[m['Group'] == 'Grand Finals']['Winner']).most_common(1)[0][0]
player_rows = []
for pl in players:
    player_rows.append(dict(
        name=pl, country=country.get(pl, '-'), legion=legion.get(pl, ''),
        elo=None if pd.isna(elo.get(pl, float('nan'))) else int(elo[pl]),
        group=group_of.get(pl, '?'), wins=wins[pl], losses=losses[pl],
        games=wins[pl] + losses[pl],
        reach='Champion' if pl == champion else ('Grand Finals' if pl in gf else ('Top 8' if pl in top8 else 'Groups')),
    ))

# ---- head to head (directed: winner -> loser), and series (unordered pair) totals
h2h = defaultdict(int)
for _, row in m.iterrows(): h2h[(row['Winner'], row['Loser'])] += 1
h2h_rows = [dict(winner=a, loser=b, games=n) for (a, b), n in sorted(h2h.items())]

# ---- civ stats overall and by stage, plus matchups
civ_rows = []
known = m[m['Known civ']]
for _, c in civs.iterrows():
    civ_rows.append(dict(civ=c['Civ'], picked=int(c['Picked']), wins=int(c['Wins']), losses=int(c['Losses']),
                         win_rate=float(c['Win %']), pick_rate=float(c['Pick %'])))
stage_order = ['Groups', 'Top 8', 'Grand Finals']
civ_stage = defaultdict(lambda: dict(wins=0, losses=0))
for _, row in known.iterrows():
    civ_stage[(row['Winner civ'], row['Stage'])]['wins'] += 1
    civ_stage[(row['Loser civ'], row['Stage'])]['losses'] += 1
civ_stage_rows = [dict(civ=c, stage=s, wins=v['wins'], losses=v['losses'], games=v['wins'] + v['losses'])
                  for (c, s), v in civ_stage.items()]
civ_matchups = Counter((row['Winner civ'], row['Loser civ']) for _, row in known.iterrows())
civ_matchup_rows = [dict(winner=a, loser=b, games=n) for (a, b), n in civ_matchups.items()]

# ---- civ x map and player x map
civ_map = defaultdict(lambda: dict(wins=0, losses=0))
for _, row in known.iterrows():
    civ_map[(row['Winner civ'], row['Map'])]['wins'] += 1
    civ_map[(row['Loser civ'], row['Map'])]['losses'] += 1
civ_map_rows = [dict(civ=c, map=mp, wins=v['wins'], losses=v['losses']) for (c, mp), v in civ_map.items()]
player_map = defaultdict(lambda: dict(wins=0, losses=0))
for _, row in m.iterrows():
    player_map[(row['Winner'], row['Map'])]['wins'] += 1
    player_map[(row['Loser'], row['Map'])]['losses'] += 1
player_map_rows = [dict(player=pl, map=mp, wins=v['wins'], losses=v['losses']) for (pl, mp), v in player_map.items()]

# ---- player civ picks (from the long record sheet)
rr = r[r['Civ'].notna() & (r['Civ'] != '-')]
player_civ = Counter(zip(rr['Player'], rr['Civ']))
player_civ_wins = Counter((a, b) for a, b, w in zip(rr['Player'], rr['Civ'], rr['W/L']) if w == 'Win')
player_civ_rows = [dict(player=a, civ=b, games=n, wins=player_civ_wins[(a, b)]) for (a, b), n in player_civ.items()]

# ---- maps
map_rows = [dict(map=x['Map'], picked=int(x['Picked']), admin=int(x['Admin pick']), total=int(x['Total'])) for _, x in maps.iterrows()]
map_wins_stage = Counter(zip(m['Map'], m['Stage']))

# ---- countries
country_rows = []
for c, n in Counter(m['Country Winner'].fillna('-')).items():
    country_rows.append(dict(country=c, wins=int(n), players=sum(1 for pl in players if country.get(pl) == c)))

# ---- timeline: every game in order with streak bookkeeping per player
timeline = []
streak = defaultdict(int)
for _, row in m.sort_values('Game#').iterrows():
    w, l = row['Winner'], row['Loser']
    streak[w] = streak[w] + 1 if streak[w] >= 0 else 1
    streak[l] = streak[l] - 1 if streak[l] <= 0 else -1
    timeline.append(dict(game=int(row['Game#']), group=row['Group'], stage=row['Stage'], a=row['Player A'], b=row['Player B'],
                         winner=w, loser=l, map=row['Map'], wciv=row['Winner civ'], lciv=row['Loser civ'],
                         admin=bool(row['Admin Map'] == 'Yes'), w_streak=streak[w], l_streak=streak[l]))

# ---- sankey: Group -> outcome stage -> result
sankey_links = Counter()
for pr in player_rows:
    g = f"Group {pr['group']}"
    if pr['reach'] == 'Groups':
        sankey_links[(g, 'Out in groups')] += 1
    else:
        sankey_links[(g, 'Top 8')] += 1
        if pr['reach'] in ('Grand Finals', 'Champion'):
            sankey_links[('Top 8', 'Grand Finals')] += 1
            sankey_links[('Grand Finals', 'Champion' if pr['reach'] == 'Champion' else 'Runner-up')] += 1
        else:
            sankey_links[('Top 8', 'Out in Top 8')] += 1
sankey_rows = [dict(source=a, target=b, value=n) for (a, b), n in sankey_links.items()]

out = dict(
    meta=dict(event='Decimation Cup 3', games=len(m), known_civ_games=int(m['Known civ'].sum()), players=len(players),
              champion=champion, stages=stage_order),
    players=player_rows, h2h=h2h_rows, civs=civ_rows, civ_stage=civ_stage_rows, civ_matchups=civ_matchup_rows,
    civ_map=civ_map_rows, player_map=player_map_rows, player_civ=player_civ_rows, maps=map_rows,
    countries=country_rows, timeline=timeline, sankey=sankey_rows,
    legions=[dict(legion=x['Legion name'], wins=int(x['Wins'])) for _, x in legions.iterrows()],
)
json.dump(out, open(OUT, 'w'), indent=0)
print({k: (len(v) if isinstance(v, list) else v) for k, v in out.items()})
