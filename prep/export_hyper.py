"""Export every table inside a packaged workbook (.twbx) extract to CSV.

Usage:  python3 prep/export_hyper.py path/to/workbook.twbx data/out-folder
Needs:  pip install tableauhyperapi pandas
A .twbx is a zip; the extract lives under Data/Extracts/*.hyper.
"""
import sys, zipfile, tempfile, pathlib, re
import pandas as pd
from tableauhyperapi import HyperProcess, Telemetry, Connection

twbx, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    zipfile.ZipFile(twbx).extractall(tmp)
    hypers = list(pathlib.Path(tmp).rglob('*.hyper'))
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        for h in hypers:
            with Connection(hp.endpoint, str(h)) as c:
                for schema in c.catalog.get_schema_names():
                    for t in c.catalog.get_table_names(schema):
                        cols = [str(col.name).strip('"') for col in c.catalog.get_table_definition(t).columns]
                        rows = c.execute_list_query(f'SELECT * FROM {t}')
                        # "Matches_573687CC..." -> matches.csv
                        name = re.sub(r'_[0-9A-F]{32}$', '', str(t.name).strip('"')).lower().replace(' ', '_').replace('-', '_')
                        pd.DataFrame(rows, columns=cols).to_csv(out / f'{name}.csv', index=False)
                        print(f'{name}.csv  {len(rows)} rows  {cols}')
