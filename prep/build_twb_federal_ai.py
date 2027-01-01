"""Build tableau/federal-ai.twb + .twbx from data/public/federal-ai/*.csv.

Run from the repo root, after prep/prep_federal_ai.py:  python3 prep/build_twb_federal_ai.py
Writes tableau/federal-ai.twb, tableau/federal-ai.twbx and tableau/Data/federal-ai/*.csv
"""
import csv, pathlib, sys
from collections import Counter
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from twb import DataSource, Sheet, Dashboard, workbook_xml, write_csv, package

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'data' / 'public' / 'federal-ai'; OUT = ROOT / 'tableau'; OUT.mkdir(exist_ok=True)
NAME = 'federal-ai'; FOLDER = f'Data/{NAME}'
IMPACT = {'Rights-impacting': '#3d8fe0', 'Safety-impacting': '#cb8418', 'Both': '#dc4f93', 'Not determined': '#7c83ad', 'Neither': '#4a5287'}
ANSWER = {'Yes': '#86ae1c', 'Partial, planned or other': '#a9afd0', 'No': '#c9453a', 'Not answered': '#4a5287'}
YEAR = {'2024': '#a9afd0', '2025': '#86ae1c'}
STAGES = ['Initiated', 'Acquisition and/or Development', 'Implementation and Assessment', 'Operation and Maintenance', 'Retired', 'Other or not stated']
QUESTIONS = {'impact_assessment': 'Impact assessment', 'independent_evaluation': 'Independent evaluation', 'real_world_testing': 'Real-world testing',
             'monitoring': 'Monitoring after launch', 'opt_out': 'Opt-out', 'ato': 'Authority to operate'}
BG = '#0c0e22'; ACCENT = '#c3ee52'

def read(f): return list(csv.DictReader(open(SRC / f, encoding='utf-8', newline='')))

def main():
    U, L = read('use_cases.csv'), read('use_cases_2025.csv')
    topics = [t for t, _ in Counter(r['topic'] for r in U).most_common()]
    topics = [t for t in topics if t not in ('Other', 'Not stated')] + ['Other', 'Not stated']
    base = ['case_id', 'agency_abbr', 'agency', 'bureau', 'use_case', 'topic', 'stage', 'impact', 'developed_by', 'pii', 'risk_scope']
    cases = [dict({k: r[k] for k in base}, is_impacting=r['is_impacting'], topic_order=topics.index(r['topic']) + 1, stage_order=STAGES.index(r['stage']) + 1, cases=1) for r in U]
    flagged = [r for r in U if r['is_impacting'] == '1']
    score = [dict(case_id=r['case_id'], agency_abbr=r['agency_abbr'], impact=r['impact'], risk_scope=r['risk_scope'], question=q, question_order=i + 1, answer=r[k],
                  answer_order=list(ANSWER).index(r[k]) + 1, cases=1) for r in flagged for i, (k, q) in enumerate(QUESTIONS.items())]
    n = {y: Counter(r['agency_abbr'] for r in rows) for y, rows in (('2024', U), ('2025', L))}
    f = {'2024': Counter(r['agency_abbr'] for r in flagged), '2025': Counter(r['agency_abbr'] for r in L if r['is_high_impact'] == '1')}
    top = sorted(set(n['2024']) | set(n['2025']), key=lambda a: (-max(n['2024'][a], n['2025'][a]), a))[:20]
    years = [dict(agency_abbr=a, agency_rank=i + 1, year=y, use_cases=n[y][a], flagged=f[y][a], flagged_share=round(f[y][a] / n[y][a], 4)) for i, a in enumerate(top) for y in ('2024', '2025') if n[y][a]]

    S, I, D, M = 'string', 'integer', 'dimension', 'measure'
    case_cols = [('case_id', I, D)] + [(c, S, D) for c in base[1:]] + [('is_impacting', I, D), ('topic_order', I, M), ('stage_order', I, M), ('cases', I, M)]
    dsU = DataSource('faicases', 'Federal AI use cases 2024', FOLDER, 'use_cases.csv', case_cols)
    dsF = DataSource('faiflagged', 'Rights- and safety-impacting cases', FOLDER, 'impacting_cases.csv', case_cols)
    dsQ = DataSource('faiscore', 'Governance scorecard (long)', FOLDER, 'scorecard.csv',
                     [('case_id', I, D), ('agency_abbr', S, D), ('impact', S, D), ('risk_scope', S, D), ('question', S, D), ('question_order', I, M), ('answer', S, D), ('answer_order', I, M), ('cases', I, M)])
    dsY = DataSource('faiyears', '2024 vs 2025, top 20 agencies', FOLDER, 'years.csv',
                     [('agency_abbr', S, D), ('agency_rank', I, M), ('year', S, D), ('use_cases', I, M), ('flagged', I, M), ('flagged_share', 'real', M)])

    def stacked(name, field, title, order=None):
        by = dsU.meas(order, 'min') if order else dsU.meas('cases')
        return Sheet(name, dsU, rows=dsU.dim(field), cols=dsU.meas('cases'), mark='Bar', color=dsU.dim('impact'), palette=(dsU.dim('impact'), IMPACT),
                     tooltip=(dsU.dim('agency'),) if field == 'agency_abbr' else (), sorts=((dsU.dim(field), by, 'ASC' if order else 'DESC'),), title=title)
    table_rows = [dsF.dim(c) for c in ('agency_abbr', 'bureau', 'use_case', 'topic', 'stage')]
    nested = table_rows[-1]
    for r in reversed(table_rows[:-1]): nested = f'({r} / {nested})'
    sheets = [
        stacked('Agencies', 'agency_abbr', 'AI use cases by agency, split by impact on rights and safety'),
        stacked('Topics', 'topic', 'Use cases by topic area', 'topic_order'),
        stacked('Stages', 'stage', 'Stage of development', 'stage_order'),
        Sheet('Scorecard', dsQ, rows=dsQ.dim('answer'), cols=f"({dsQ.dim('question')} / {dsQ.meas('cases')})", mark='Bar', color=dsQ.dim('answer'),
              palette=(dsQ.dim('answer'), ANSWER), text=dsQ.meas('cases'), labels=True, title=f'Governance questions, {len(flagged)} rights- and safety-impacting cases',
              sorts=((dsQ.dim('answer'), dsQ.meas('answer_order', 'min'), 'ASC'), (dsQ.dim('question'), dsQ.meas('question_order', 'min'), 'ASC'))),
        stacked('Built by', 'developed_by', 'In-house, contractor or both'),
        stacked('Personal information', 'pii', 'Involves personally identifiable information'),
        Sheet('2024 vs 2025', dsY, rows=dsY.dim('agency_abbr'), cols=dsY.meas('use_cases'), mark='Circle', color=dsY.dim('year'), palette=(dsY.dim('year'), YEAR),
              tooltip=(dsY.meas('flagged'), dsY.meas('flagged_share')), sorts=((dsY.dim('agency_abbr'), dsY.meas('agency_rank', 'min'), 'ASC'),), title='Reported use cases, 2024 and 2025, top 20 agencies'),
        Sheet('Case table', dsF, rows=nested, mark='Text', text=dsF.dim('impact'), color=dsF.dim('impact'), palette=(dsF.dim('impact'), {k: IMPACT[k] for k in list(IMPACT)[:3]}),
              title='The rights- and safety-impacting cases'),
    ]
    sub = ('OMB Federal Agency AI Use Case Inventory, 2024 (as of January 23, 2025) with a 2025 comparison (as of April 13, 2026). US federal government work, public domain. '
           f'{len(U):,} use cases, {len(flagged)} of them marked rights- or safety-impacting.')
    z = lambda name, x, y, w, h: dict(kind='sheet', name=name, x=x, y=y, w=w, h=h)
    dash = Dashboard('Where Washington Uses AI', [dict(kind='text', x=1, y=1, w=98, h=7, runs=[dict(t='Where Washington Uses AI\n', bold=True, size=24, color=ACCENT, font='Tableau Bold'), dict(t=sub, size=11, color='#a9afd0')]),
        z('Agencies', 1, 9, 36, 44), z('Topics', 38, 9, 31, 25), z('Stages', 38, 35, 31, 18), z('2024 vs 2025', 70, 9, 29, 44),
        z('Scorecard', 1, 54, 68, 20), z('Built by', 70, 54, 29, 10), z('Personal information', 70, 64, 29, 10), z('Case table', 1, 75, 98, 24)], width=1600, height=1500, bg=BG)
    files = {'use_cases.csv': cases, 'impacting_cases.csv': [c for c in cases if c['is_impacting'] == '1'], 'scorecard.csv': score, 'years.csv': years}
    arc = []
    for fn, rows in files.items():
        p = OUT / FOLDER / fn; write_csv(p, rows, list(rows[0])); arc.append((f'{FOLDER}/{fn}', p)); print(fn, len(rows), 'rows')
    twb = OUT / f'{NAME}.twb'; twb.write_text(workbook_xml([dsU, dsF, dsQ, dsY], sheets, [dash]), encoding='utf-8')
    print('ok:', twb.relative_to(ROOT), package(twb, arc).relative_to(ROOT), len(sheets), 'sheets')

if __name__ == '__main__':
    main()
