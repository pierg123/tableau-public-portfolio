"""Steam Games Dataset (FronkonGames, CC BY 4.0) -> dashboards/data/steam.json"""
import pandas as pd, numpy as np, json, re, sys

def dumpc(obj, fh, **kw):
    """json.dump with NaN -> null (pandas leaves NaN floats in records)."""
    txt = json.dumps(obj, **kw)
    fh.write(json.dumps(json.loads(txt, parse_constant=lambda c: None)))
src, out = sys.argv[1], sys.argv[2]
use = ['AppID','Name','Release date','Estimated owners','Price','Positive','Negative','Genres','Publishers','Developers','Average playtime forever','Metacritic score','Windows','Mac','Linux','Peak CCU']
df = pd.read_csv(src, usecols=use, low_memory=False)
df['date'] = pd.to_datetime(df['Release date'], errors='coerce', format='mixed')
df = df[df['date'].notna()].copy()
df['year'] = df['date'].dt.year; df['month'] = df['date'].dt.month
df = df[(df['year'] >= 2006) & (df['year'] <= 2026)]
df = df[~df['Name'].fillna('').str.contains('playtest|demo|soundtrack|server', case=False, regex=True)]   # keep games, not playtests/demos/OSTs/dedicated servers
own = df['Estimated owners'].fillna('0 - 0').str.replace(',', '').str.split(' - ', expand=True).astype(float)
df['owners_mid'] = (own[0] + own[1]) / 2
df['reviews'] = df['Positive'].fillna(0) + df['Negative'].fillna(0)
df['pos_ratio'] = np.where(df['reviews'] > 0, df['Positive'] / df['reviews'].replace(0, np.nan), np.nan)
df['genre1'] = df['Genres'].fillna('').str.split(',').str[0].str.strip().replace('', 'Unlisted')
df['is_free'] = df['Price'].fillna(0) == 0
df['price_band'] = pd.cut(df['Price'].fillna(0), [-0.01, 0, 4.99, 9.99, 19.99, 39.99, 59.99, 10000], labels=['Free','<$5','$5–10','$10–20','$20–40','$40–60','$60+'])
print(len(df), 'games with dates')

# 1. releases per year by top genres (streamgraph)
topg = df['genre1'].value_counts().head(8).index.tolist()
df['g8'] = np.where(df['genre1'].isin(topg), df['genre1'], 'Other')
stream = df.groupby(['year','g8']).size().reset_index(name='n')
# 2. price band x rating bucket heat (reviewed games only, >=50 reviews)
rv = df[df['reviews'] >= 50].copy()
rv['rating_bucket'] = pd.cut(rv['pos_ratio'], [0,.5,.6,.7,.8,.9,.95,1.0001], labels=['<50%','50–60','60–70','70–80','80–90','90–95','95%+'], include_lowest=True)
heat = rv.groupby(['price_band','rating_bucket'], observed=True).agg(n=('AppID','size'), owners=('owners_mid','sum'), play=('Average playtime forever','median')).reset_index()
# 3. long tail: reviews distribution per release year (share of games by review count band)
df['review_band'] = pd.cut(df['reviews'], [-1,0,9,99,999,9999,1e9], labels=['0','1–9','10–99','100–999','1k–10k','10k+'])
tail = df.groupby(['year','review_band'], observed=True).size().reset_index(name='n')
# 4. month seasonality x year (radial)
season = df.groupby(['year','month']).size().reset_index(name='n')
# 5. hits: top 120 by owners, with genre, year, price, rating
hits = df.sort_values('owners_mid', ascending=False).head(120)[['Name','year','genre1','g8','Price','owners_mid','pos_ratio','reviews','Average playtime forever','Publishers']].rename(columns={'Name':'name','Price':'price','Average playtime forever':'playtime','Publishers':'publisher','owners_mid':'owners'})
hits['pos_ratio'] = hits['pos_ratio'].round(3)
# 6. platforms by year
plat = df.groupby('year').agg(games=('AppID','size'), mac=('Mac','mean'), linux=('Linux','mean'), free=('is_free','mean'), median_price=('Price','median')).reset_index()
# 7. publishers: top 12 by number of releases, per year
pubs = df.assign(pub=df['Publishers'].fillna('').str.split(',').str[0].str.strip())
pubs = pubs[pubs['pub'] != '']
toppub = pubs['pub'].value_counts().head(12).index.tolist()
pubyear = pubs[pubs['pub'].isin(toppub)].groupby(['year','pub']).size().reset_index(name='n')
meta = dict(games=int(len(df)), reviewed=int(len(rv)), years=[int(df['year'].min()), int(df['year'].max())],
            free_share=float(df['is_free'].mean()), no_reviews_share=float((df['reviews']==0).mean()),
            total_owners=float(df['owners_mid'].sum()))
dumpc(dict(meta=meta, genres=topg, stream=stream.to_dict('records'), heat=heat.astype({'price_band':str,'rating_bucket':str}).to_dict('records'),
               tail=tail.astype({'review_band':str}).to_dict('records'), season=season.to_dict('records'), hits=hits.to_dict('records'),
               platforms=plat.round(3).to_dict('records'), pubyear=pubyear.to_dict('records')), open(out,'w'), default=lambda o: None if pd.isna(o) else float(o))
print(meta)
