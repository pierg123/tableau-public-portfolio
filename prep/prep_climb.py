"""OpenBeta user ratings (CC0) by state + boulder stars -> dashboards/data/climb.json"""
import pandas as pd, numpy as np, json, sys, glob, re, ast, os

def dumpc(obj, fh, **kw):
    """json.dump with NaN -> null (pandas leaves NaN floats in records)."""
    txt = json.dumps(obj, **kw)
    fh.write(json.dumps(json.loads(txt, parse_constant=lambda c: None)))
src, out = sys.argv[1], sys.argv[2]
frames=[]
for f in sorted(glob.glob(os.path.join(src,'ratings','*-ratings.csv.zip'))):
    st=os.path.basename(f)[:2].upper()
    df=pd.read_csv(f, compression='zip'); df['st']=st; frames.append(df)
r=pd.concat(frames, ignore_index=True)
print(len(r),'ratings', r['route_id'].nunique(),'routes', r['users'].nunique(),'users')
def types(s):
    try: d=ast.literal_eval(s)
    except Exception: return 'other'
    for k in ('boulder','sport','trad','tr','alpine','ice','aid','mixed'):
        if d.get(k): return k
    return 'other'
r['type1']=r['type'].map(types)
# grade normalisation: YDS 5.x and V grades
def yds_num(g):
    m=re.match(r'5\.(\d+)([a-d]?)', str(g))
    if not m: return None
    n=int(m.group(1)); l=m.group(2)
    return n + {'':0,'a':0,'b':.25,'c':.5,'d':.75}[l]
def vgrade(g):
    m=re.match(r'V(\d+)', str(g)); return int(m.group(1)) if m else None
r['yds']=r['grade'].map(yds_num); r['v']=r['grade'].map(vgrade)
routes=r.groupby(['route_id','st']).agg(name=('name','first'),grade=('grade','first'),type1=('type1','first'),yds=('yds','first'),v=('v','first'),
                                        votes=('ratings','size'),stars=('ratings','mean')).reset_index()
print(routes['type1'].value_counts().to_dict())
# 1. grade pyramid: route counts by YDS grade (rounded to 5.x) for sport vs trad, and V grade for boulders
r2=routes.copy(); r2['yds_i']=r2['yds'].round().astype('Int64')
pyr=r2[r2['type1'].isin(['sport','trad'])&r2['yds_i'].notna()].groupby(['type1','yds_i']).size().reset_index(name='routes')
pyr_v=r2[(r2['type1']=='boulder')&r2['v'].notna()].groupby('v').size().reset_index(name='routes')
# 2. state summary
srows=[]
for st,g in routes.groupby('st'):
    tc=g['type1'].value_counts()
    srows.append(dict(st=st, routes=int(len(g)), votes=int(g['votes'].sum()), stars=float(g['stars'].mean()),
                      sport=int(tc.get('sport',0)), trad=int(tc.get('trad',0)), boulder=int(tc.get('boulder',0)), tr=int(tc.get('tr',0)), alpine=int(tc.get('alpine',0)),
                      median_yds=float(g['yds'].median()) if g['yds'].notna().any() else None,
                      users=int(r[r['st']==st]['users'].nunique())))
# 3. classics: Bayesian-weighted stars, by grade band, top 60
C=20; m=routes['stars'].mean()
routes['bayes']=(routes['votes']*routes['stars']+C*m)/(routes['votes']+C)
classics=routes[routes['votes']>=30].sort_values('bayes',ascending=False).head(80)[['name','st','grade','type1','votes','stars','bayes','yds','v']].round(3)
# 4. ridgeline: distribution of route mean stars by YDS band (sport+trad)
rb=routes[routes['yds'].notna()&(routes['votes']>=5)].copy(); rb['band']=rb['yds'].round().astype(int).clip(5,14)
rb['sbin']=(rb['stars']*4).round()/4
ridge=rb.groupby(['band','sbin']).size().reset_index(name='n')
# 5. travel chord: users rating in more than one state -> pair counts (top states)
top=[s['st'] for s in sorted(srows,key=lambda s:-s['votes'])[:10]]
u=r[r['st'].isin(top)].groupby('users')['st'].agg(lambda s: sorted(set(s)))
pairs={}
for sts in u:
    if len(sts)>1:
        for i in range(len(sts)):
            for j in range(i+1,len(sts)): pairs[(sts[i],sts[j])]=pairs.get((sts[i],sts[j]),0)+1
chord=[dict(a=a,b=b,users=n) for (a,b),n in pairs.items()]
# boulder stars/safety csv
b=pd.read_csv(os.path.join(src,'curated_datasets','Boulder_Safety_and_Stars.csv'))
b['v']=b['Vermin'].map(vgrade); bs=b[b['v'].notna()].groupby('v').agg(n=('ID','size'),stars=('stars','mean'),votes=('votes','sum')).reset_index()
meta=dict(ratings=int(len(r)),routes=int(len(routes)),users=int(r['users'].nunique()),states=int(routes['st'].nunique()),top_states=top)
dumpc(dict(meta=meta,pyramid=pyr.astype({'yds_i':int}).to_dict('records'),pyramid_v=pyr_v.astype({'v':int}).to_dict('records'),states=srows,classics=classics.to_dict('records'),
               ridge=ridge.to_dict('records'),chord=chord,boulders=bs.round(3).astype({'v':int}).to_dict('records')),open(out,'w'),default=lambda o:None if pd.isna(o) else float(o))
print(meta)
