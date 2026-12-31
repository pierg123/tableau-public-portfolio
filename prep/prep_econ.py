"""World Bank GDP + population (via datahub/datasets, CC BY 4.0) -> dashboards/data/econ.json"""
import pandas as pd, numpy as np, json, sys

def dumpc(obj, fh, **kw):
    """json.dump with NaN -> null (pandas leaves NaN floats in records)."""
    txt = json.dumps(obj, **kw)
    fh.write(json.dumps(json.loads(txt, parse_constant=lambda c: None)))
gdp, pop, cc, out = sys.argv[1:5]
g=pd.read_csv(gdp); p=pd.read_csv(pop); c=pd.read_csv(cc, low_memory=False)
region=dict(zip(c['ISO3166-1-Alpha-3'], c['Region Name'])); sub=dict(zip(c['ISO3166-1-Alpha-3'], c['Sub-region Name']))
g=g.rename(columns={'Country Name':'name','Country Code':'code','Year':'year','Value':'gdp'})
p=p.rename(columns={'Country Code':'code','Year':'year','Value':'pop'})[['code','year','pop']]
d=g.merge(p,on=['code','year'],how='left')
d['region']=d['code'].map(region); d['subregion']=d['code'].map(sub)
countries=d[d['region'].notna()&(d['region']!='')].copy()
countries['gdp_pc']=countries['gdp']/countries['pop']
print(countries['code'].nunique(),'countries', countries['year'].min(), countries['year'].max())
# 1. race: top 15 economies per year
race=[]
for y,gg in countries.groupby('year'):
    top=gg.sort_values('gdp',ascending=False).head(15)
    for i,(_,row) in enumerate(top.iterrows()): race.append(dict(year=int(y),code=row['code'],name=row['name'],rank=i+1,gdp=float(row['gdp']),region=row['region']))
# 2. region share of world GDP per year
reg=countries.groupby(['year','region'])['gdp'].sum().reset_index()
# 3. growth stripes: annual nominal growth for G20-ish set 1961-2025
G=['USA','CHN','JPN','DEU','IND','GBR','FRA','BRA','ITA','CAN','RUS','KOR','AUS','MEX','ESP','IDN','TUR','SAU','ARG','ZAF']
s=countries[countries['code'].isin(G)].sort_values(['code','year']).copy()
s['growth']=s.groupby('code')['gdp'].pct_change()
stripes=s[s['growth'].notna()][['code','name','year','growth']].round(4)
# 4. bubble: gdp per capita vs population, by year (every 5 years + latest)
latest=int(countries['year'].max())
years=[y for y in range(1960,latest+1,5)]+[latest]
bub=countries[countries['year'].isin(years)&countries['gdp_pc'].notna()&countries['pop'].notna()][['code','name','year','gdp','pop','gdp_pc','region']].round(2)
# 5. china vs us ratio, and 'overtakes': pairs where rank swaps (from race)
ratio=countries.pivot(index='year',columns='code',values='gdp')
cu=(ratio['CHN']/ratio['USA']).dropna().round(4).reset_index().rename(columns={0:'ratio'}); cu.columns=['year','ratio']
meta=dict(countries=int(countries['code'].nunique()),years=[int(countries['year'].min()),latest],world_gdp_latest=float(countries[countries['year']==latest]['gdp'].sum()),
          regions=sorted(countries['region'].unique()))
dumpc(dict(meta=meta,race=race,regions=reg.round(0).to_dict('records'),stripes=stripes.to_dict('records'),bubble=bub.to_dict('records'),china_us=cu.to_dict('records')),
          open(out,'w'),default=lambda o:None if pd.isna(o) else float(o))
print(meta)
