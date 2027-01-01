"""OMB Federal AI Use Case Inventory, 2024 and 2025 (US federal government work, public domain)
-> dashboards/public-data/federal-ai.json + data/public/federal-ai/*.csv

Run from the repo root:  python3 prep/prep_federal_ai.py
Downloads the two consolidated CSVs to data/raw/federal-ai/ (not committed), cleans them and writes:
  data/public/federal-ai/use_cases.csv        2024, one row per use case, short column names
  data/public/federal-ai/use_cases_2025.csv   2025, one row per use case, only the columns the comparison needs
  dashboards/public-data/federal-ai.json      what the page reads
"""
import json, pathlib, re, urllib.request
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'raw' / 'federal-ai'; PUB = ROOT / 'data' / 'public' / 'federal-ai'
OUT = ROOT / 'dashboards' / 'public-data' / 'federal-ai.json'
GH = 'https://raw.githubusercontent.com/ombegov/'
SRC = {2024: GH + '2024-Federal-AI-Use-Case-Inventory/main/data/2024_consolidated_ai_inventory_raw_v2.csv',
       2025: GH + '2025-Federal-Agency-AI-Use-Case-Inventory/main/Data/2025_individually_reported_AI_use_cases.csv'}
# the dates the two repositories give for their own summaries (README, "As of ...")
AS_OF = {2024: 'January 23, 2025', 2025: 'April 13, 2026'}
EXPECT = {2024: (2133, 351), 2025: (3611, 445)}   # totals those READMEs publish: use cases, impacting / high-impact

def fetch(year):
    RAW.mkdir(parents=True, exist_ok=True); p = RAW / f'inventory_{year}.csv'
    with urllib.request.urlopen(SRC[year], timeout=120) as r: p.write_bytes(r.read())
    return p

def clean(s):
    """One line, single spaces, no non-breaking spaces, em dashes as plain hyphens."""
    return re.sub(r'\s+', ' ', str(s).replace('\u00a0', ' ').replace('\u2014', '-')).strip()

def load(path, enc):
    d = pd.read_csv(path, dtype=str, keep_default_na=False, encoding=enc)
    d.columns = [clean(c) for c in d.columns]
    return d.map(clean)

def col(d, start):
    """Find a survey question by how it starts, so a wording change later in the question does not break the script."""
    hit = [c for c in d.columns if c.lower().startswith(start.lower())]
    assert len(hit) == 1, (start, hit)
    return d[hit[0]]

NA = {'n/a', 'na', 'not applicable', 'ai is not safety or rights-impacting.'}
def blank(v): return v == ''
def na(v): return v.lower() in NA or v.lower().startswith(('n/a', 'does not apply', 'use case is not safety'))

# ---------------------------------------------------------------- recodes, 2024
def impact(v):
    l = v.lower()
    return {'rights-impacting': 'Rights-impacting', 'safety-impacting': 'Safety-impacting', 'both': 'Both', 'neither': 'Neither'}.get(l, 'Not determined')

STAGE = {'Initiated': 'Initiated', 'Planned': 'Initiated', 'Ideation': 'Initiated',
         'Acquisition and/or Development': 'Acquisition and/or Development', 'Implementation and Assessment': 'Implementation and Assessment',
         'Operation and Maintenance': 'Operation and Maintenance', 'In production': 'Operation and Maintenance', 'In mission': 'Operation and Maintenance',
         'Retired': 'Retired'}
def stage(v): return STAGE.get(v, 'Other or not stated')

def topic(v):
    l = v.lower()
    if not l: return 'Not stated'
    if l.startswith('diplomacy'): return 'Diplomacy & Trade'
    if 'mission-enabling' in l: return 'Mission-Enabling'
    if l.startswith('government services'): return 'Government Services'
    if l in ('transportation', 'ai used in transportation operations'): return 'Transportation'
    if v in ('Law & Justice', 'Health & Medical', 'Science & Space', 'Education & Workforce', 'Energy & the Environment', 'Emergency Management'): return v
    return 'Other'   # "Other" itself plus the agency-made labels (Deep Learning, NLP, Internal DOT Research Project, ...)

def developed(v):
    l = v.lower()
    if l.startswith(('developed in-house', 'no contract')): return 'In-house'
    if l.startswith(('developed with contracting', 'exclusively')): return 'Contractor'
    if l.startswith(('developed with both', 'developed with a combination')): return 'Both'
    return 'Not stated'

def yesno(v):
    l = v.lower()
    return 'Yes' if l.startswith('yes') else 'No' if l.startswith('no') and not na(v) else 'Not stated'

PART = 'Partial, planned or other'
def gov(v):
    """Yes / No / Partial, planned or other / Not applicable / Not answered, for the six scorecard questions."""
    l = v.lower()
    if blank(v): return 'Not answered'
    if na(v): return 'Not applicable'
    if l in ('true',) or l.startswith(('yes', 'performance evaluation', 'impact evaluation', 'intermittent', 'automated', 'established process')): return 'Yes'
    if l.startswith('no'): return 'No'
    return PART      # planned or in progress, benchmark test only, requirement waived by the agency's chief AI officer, "Other"

def extension(v):
    l = v.lower()
    return 'Requested' if l.startswith('yes') else 'Not requested' if l.startswith('no') and not na(v) else 'Not stated'

def scope(r):
    """Did OMB's 2024 instructions require this use case to answer the risk questions?"""
    if r['impact'] not in IMPACTING: return 'Not rights- or safety-impacting'
    if r['stage'] not in ('Implementation and Assessment', 'Operation and Maintenance'): return 'Not live (earlier stage or retired)'
    return {'Requested': 'Extension requested', 'Not requested': 'Answers required', 'Not stated': 'Extension question left blank'}[r['extension']]
IMPACTING = ('Rights-impacting', 'Safety-impacting', 'Both')
SCOPES = ['Answers required', 'Extension requested', 'Extension question left blank', 'Not live (earlier stage or retired)']

def iso(v):
    d = pd.to_datetime(v, errors='coerce', format='%m/%d/%Y')
    return '' if pd.isna(d) or not 1990 <= d.year <= 2035 else d.strftime('%Y-%m-%d')

def tidy_2024(d):
    t = pd.DataFrame({
        'agency_abbr': col(d, 'Agency Abbreviation'), 'agency': d['Agency'], 'bureau': d['Bureau'], 'use_case': col(d, 'Use Case Name'),
        'topic': col(d, 'Use Case Topic Area').map(topic), 'topic_reported': col(d, 'Use Case Topic Area'),
        'stage': d['Stage of Development'].map(stage), 'stage_reported': d['Stage of Development'],
        'impact': col(d, 'Is the AI use case rights-impacting').map(impact), 'impact_reported': col(d, 'Is the AI use case rights-impacting'),
        'developed_by': col(d, 'Was the AI system involved').map(developed), 'pii': col(d, 'Does this AI use case involve personally').map(yesno),
        'extension': col(d, 'Has your agency requested an extension').map(extension),
        'impact_assessment': col(d, 'Has an AI impact assessment').map(gov), 'independent_evaluation': col(d, 'Has an independent evaluation').map(gov),
        'real_world_testing': col(d, 'Has the AI use case been tested').map(gov), 'monitoring': col(d, 'Is there a process to monitor').map(gov),
        'opt_out': col(d, 'Where practicable and consistent').map(gov), 'ato': col(d, 'Does this AI use case have an associated Authority').map(gov),
        'date_initiated': col(d, 'Date Initiated').map(iso), 'date_implemented': col(d, 'Date Implemented').map(iso),
        'purpose': col(d, 'What is the intended purpose')})
    t.insert(0, 'case_id', range(1, len(t) + 1))
    t['bureau'] = t['bureau'].replace('', 'Not stated')
    t['is_impacting'] = t['impact'].isin(IMPACTING).astype(int)
    t['risk_scope'] = t.apply(scope, axis=1)
    return t

def tidy_2025(e):
    t = pd.DataFrame({'agency_abbr': e['agency'], 'agency': e['agency_name'], 'bureau': e['agency_bureau'].replace('', 'Not stated'), 'use_case': e['use_case_name'],
                      'topic': e['topic_area'].replace('', 'Not stated'), 'stage': e['development_stage'].replace('', 'Not stated'),
                      'high_impact': e['is_high_impact'].replace('', 'Not stated')})
    t.insert(0, 'case_id', range(1, len(t) + 1))
    t['is_high_impact'] = (t['high_impact'] == 'High-impact').astype(int)
    return t

def main():
    a = tidy_2024(load(fetch(2024), 'cp1252')); b = tidy_2025(load(fetch(2025), 'utf-8-sig'))
    for y, t, f in ((2024, a, 'is_impacting'), (2025, b, 'is_high_impact')):
        got = (len(t), int(t[f].sum()))
        print(y, 'rows, flagged:', got, 'matches the repository README' if got == EXPECT[y] else f'DIFFERS from the README {EXPECT[y]}: the source has changed, update AS_OF and the texts')
    PUB.mkdir(parents=True, exist_ok=True)
    a.to_csv(PUB / 'use_cases.csv', index=False); b.to_csv(PUB / 'use_cases_2025.csv', index=False)

    dims = {'agency': a['agency_abbr'].value_counts().sort_index().sort_values(ascending=False, kind='stable').index.tolist(),
            'impact': ['Rights-impacting', 'Safety-impacting', 'Both', 'Not determined', 'Neither'],
            'topic': a['topic'].value_counts().index.tolist(),
            'stage': ['Initiated', 'Acquisition and/or Development', 'Implementation and Assessment', 'Operation and Maintenance', 'Retired', 'Other or not stated'],
            'developed_by': ['In-house', 'Contractor', 'Both', 'Not stated'], 'pii': ['Yes', 'No', 'Not stated'],
            'scope': SCOPES + ['Not rights- or safety-impacting'], 'answer': ['Yes', PART, 'No', 'Not answered', 'Not applicable']}
    Q = ['impact_assessment', 'independent_evaluation', 'real_world_testing', 'monitoring', 'opt_out', 'ato']
    keys = [('agency_abbr', 'agency'), ('impact', 'impact'), ('topic', 'topic'), ('stage', 'stage'), ('developed_by', 'developed_by'), ('pii', 'pii'), ('risk_scope', 'scope')] + [(q, 'answer') for q in Q]
    rows = list(map(list, zip(*[[dims[k].index(v) for v in a[c]] for c, k in keys])))
    # names, bureaus and purposes only for the impacting cases, which are the ones the table lists; i = index into rows
    cases = [dict(i=int(r.case_id) - 1, name=r.use_case, bureau=r.bureau, purpose=(r.purpose[:277].rsplit(' ', 1)[0] + '...') if len(r.purpose) > 280 else r.purpose)
             for r in a[a['is_impacting'] == 1].itertuples()]
    names = {**dict(zip(b['agency_abbr'], b['agency'])), **dict(zip(a['agency_abbr'], a['agency']))}
    A = a.groupby('agency_abbr')['is_impacting'].agg(['size', 'sum']); B = b.groupby('agency_abbr')['is_high_impact'].agg(['size', 'sum'])
    comp = [dict(agency=k, n24=int(A['size'][k]) if k in A.index else None, f24=int(A['sum'][k]) if k in A.index else None,
                 n25=int(B['size'][k]) if k in B.index else None, f25=int(B['sum'][k]) if k in B.index else None) for k in sorted(set(A.index) | set(B.index))]
    comp.sort(key=lambda r: -max(r['n24'] or 0, r['n25'] or 0))
    meta = dict(as_of={str(k): v for k, v in AS_OF.items()}, source={str(k): v for k, v in SRC.items()},
                n={'2024': len(a), '2025': len(b)}, flagged={'2024': int(a['is_impacting'].sum()), '2025': int(b['is_high_impact'].sum())},
                agencies={'2024': a['agency_abbr'].nunique(), '2025': b['agency_abbr'].nunique()},
                flag_blank={'2024': int((a['impact'] == 'Not determined').sum()), '2025': int((b['high_impact'] == 'Not stated').sum())},
                stage_folded=int(a['stage_reported'].isin(['Planned', 'Ideation', 'In production', 'In mission']).sum()))
    OUT.write_text(json.dumps(dict(meta=meta, dims=dims, names=names, columns=[c for c, _ in keys], rows=rows, cases=cases, compare=comp), ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(meta); print('wrote', OUT.relative_to(ROOT), OUT.stat().st_size // 1024, 'KB; use_cases.csv', (PUB / 'use_cases.csv').stat().st_size // 1024, 'KB; use_cases_2025.csv', (PUB / 'use_cases_2025.csv').stat().st_size // 1024, 'KB')

if __name__ == '__main__':
    main()
