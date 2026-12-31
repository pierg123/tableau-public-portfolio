"""County Health Rankings 2025 analytic + trends -> dashboards/data/health.json"""
import pandas as pd, numpy as np, json, sys

def dumpc(obj, fh, **kw):
    """json.dump with NaN -> null (pandas leaves NaN floats in records)."""
    txt = json.dumps(obj, **kw)
    fh.write(json.dumps(json.loads(txt, parse_constant=lambda c: None)))
analytic, trends, out = sys.argv[1], sys.argv[2], sys.argv[3]
a = pd.read_csv(analytic, low_memory=False, skiprows=[1])   # row 2 is the variable-code row
cols = {'5-digit FIPS Code':'fips','State Abbreviation':'st','Name':'name','Premature Death raw value':'ypll','Life Expectancy raw value':'life',
        'Adult Obesity raw value':'obesity','Uninsured raw value':'uninsured','Median Household Income raw value':'income','Children in Poverty raw value':'child_pov',
        'Physical Inactivity raw value':'inactive','Excessive Drinking raw value':'drinking','Air Pollution - Particulate Matter raw value':'pm25',
        'Population raw value':'pop','Primary Care Physicians raw value':'pcp','Mental Health Providers raw value':'mhp','Adult Smoking raw value':'smoking',
        'Food Insecurity raw value':'food_insec','Severe Housing Problems raw value':'housing','Broadband Access raw value':'broadband','Rural raw value':'rural'}
missing=[c for c in cols if c not in a.columns]; print('missing', missing)
d = a[[c for c in cols if c in a.columns]].rename(columns=cols)
d = d[d['fips'].astype(str).str.len()>=4].copy()
d['fips'] = d['fips'].astype(int)
for c in d.columns:
    if c not in ('st','name'): d[c] = pd.to_numeric(d[c], errors='coerce')
counties = d[(d['fips'] % 1000 != 0) & (d['fips'] != 0)].copy()      # drop state and national rows
states = d[(d['fips'] % 1000 == 0) & (d['fips'] != 0)].copy()
nation = d[d['fips']==0].iloc[0].to_dict() if (d['fips']==0).any() else {}
counties = counties[counties['life'].notna()]
print(len(counties), 'counties with life expectancy;', len(states), 'states')
# state summaries: median, min, max county life expectancy, pop-weighted obesity etc.
def wmean(g, c):
    w = g['pop'].fillna(0); v = g[c]; m = v.notna() & (w>0); return float((v[m]*w[m]).sum()/w[m].sum()) if w[m].sum() else None
srows=[]
for st, g in counties.groupby('st'):
    best = g.loc[g['life'].idxmax()]; worst = g.loc[g['life'].idxmin()]
    srows.append(dict(st=st, counties=int(len(g)), life_med=float(g['life'].median()), life_min=float(worst['life']), life_max=float(best['life']),
                      worst=worst['name'], best=best['name'], obesity=wmean(g,'obesity'), uninsured=wmean(g,'uninsured'), income=wmean(g,'income'),
                      child_pov=wmean(g,'child_pov'), inactive=wmean(g,'inactive'), smoking=wmean(g,'smoking'), pop=float(g['pop'].sum())))
# trends: premature death (measureid 1) and uninsured (85?) per state-year: take rows where county is blank (state level)
t = pd.read_csv(trends, low_memory=False)
t['measureid']=pd.to_numeric(t['measureid'],errors='coerce'); t['rawvalue']=pd.to_numeric(t['rawvalue'],errors='coerce'); t['countycode']=pd.to_numeric(t['countycode'],errors='coerce'); t = t[t['measureid'].isin([1])]
for c in ['cilow','cihigh','statecode']: t[c]=pd.to_numeric(t[c].astype(str).str.replace(',',''),errors='coerce')
t['val'] = t['rawvalue'].fillna((t['cilow']+t['cihigh'])/2)     # rawvalue is blank for this measure; CI midpoint is the published value
st_t = t[(t['countycode']==0)&(t['statecode']>0)&t['val'].notna()].copy()
st_t['year'] = st_t['yearspan'].astype(str).str[-4:].astype(int)   # labelled by the last year of the 3-year span
trend = st_t[['state','year','val']].rename(columns={'state':'st','val':'ypll'})
print('trend years', sorted(trend['year'].unique()))
# county rows, rounded
keep = ['fips','st','name','life','ypll','obesity','uninsured','income','child_pov','inactive','drinking','pm25','pop','smoking','food_insec','broadband','rural','pcp','mhp']
c = counties[[k for k in keep if k in counties.columns]].round(4)
dumpc(dict(meta=dict(counties=int(len(c)), states=int(c['st'].nunique()), nation={k:(None if pd.isna(v) else v) for k,v in nation.items() if k not in ('st','name')}),
               counties=c.to_dict('records'), states=srows, trend=trend.round(1).to_dict('records')),
          open(out,'w'), default=lambda o: None if pd.isna(o) else float(o))
print('ok')
