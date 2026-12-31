"""Minimal Tableau workbook (.twb / .twbx) writer.

A workbook is: data sources (one CSV each), worksheets (shelves + marks + encodings + style),
dashboards (absolute zones, 1/100000 units), and a zip step for the .twbx.
Written against the 18.1 workbook format (Tableau 2025.1). Field references follow Tableau's
own convention: [datasource].[none:field:nk] for dimensions, [datasource].[sum:field:qk] for measures.
"""
import html, uuid, zipfile, pathlib, csv, re

def esc(s): return html.escape(str(s), quote=True)
def uid(): return '{' + str(uuid.uuid4()).upper() + '}'
def dsname(key): return 'federated.' + re.sub(r'[^a-z0-9]', '', key.lower())[:20] + '0'

class DataSource:
    """One CSV file. cols: list of (name, datatype, role) with datatype in string/integer/real; role dimension/measure."""
    def __init__(self, key, caption, folder, filename, cols, calcs=None):
        self.key, self.caption, self.folder, self.filename, self.cols = key, caption, folder, filename, cols
        self.name = dsname(key); self.conn = 'textscan.' + re.sub(r'[^a-z0-9]', '', key.lower())[:16] + '1'
        self.calcs = calcs or []   # list of (name, datatype, role, formula)
        self.types = {c[0]: (c[1], c[2]) for c in cols}
        for n, dt, role, f in self.calcs: self.types[n] = (dt, role)

    # field reference helpers
    def dim(self, f):
        dt = self.types[f][0]; k = 'ok' if dt in ('integer', 'real') else 'nk'
        return f'[{self.name}].[none:{f}:{k}]'
    def meas(self, f, agg='sum'): return f'[{self.name}].[{agg}:{f}:qk]'
    def ref(self, f, agg=None):
        if agg: return self.meas(f, agg)
        return self.dim(f) if self.types[f][1] == 'dimension' else self.meas(f)

    def xml(self):
        cols = '\n'.join(f"            <column datatype='{dt}' name='{esc(n)}' ordinal='{i}' />" for i, (n, dt, r) in enumerate(self.cols))
        meta = '\n'.join(f"""          <metadata-record class='column'>
            <remote-name>{esc(n)}</remote-name>
            <remote-type>{130 if dt=='string' else 20 if dt=='integer' else 5}</remote-type>
            <local-name>[{esc(n)}]</local-name>
            <parent-name>[{esc(self.filename)}]</parent-name>
            <remote-alias>{esc(n)}</remote-alias>
            <ordinal>{i}</ordinal>
            <local-type>{dt}</local-type>
            <aggregation>{'Count' if dt=='string' else 'Sum'}</aggregation>
            <contains-null>true</contains-null>
          </metadata-record>""" for i, (n, dt, r) in enumerate(self.cols))
        fields = '\n'.join(f"      <column datatype='{dt}' name='[{esc(n)}]' role='{r}' type='{'nominal' if dt=='string' else ('ordinal' if r=='dimension' else 'quantitative')}' />" for n, dt, r in self.cols)
        calcs = '\n'.join(f"""      <column caption='{esc(n)}' datatype='{dt}' name='[{esc(n)}]' role='{r}' type='{'nominal' if dt=='string' else ('ordinal' if r=='dimension' else 'quantitative')}'>
        <calculation class='tableau' formula='{esc(f)}' />
      </column>""" for n, dt, r, f in self.calcs)
        tbl = self.filename.replace('.csv', '#csv')
        return f"""    <datasource caption='{esc(self.caption)}' inline='true' name='{self.name}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='{esc(self.filename)}' name='{self.conn}'>
            <connection class='textscan' directory='{esc(self.folder)}' filename='{esc(self.filename)}' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='{self.conn}' name='{esc(self.filename)}' table='[{esc(tbl)}]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>
{cols}
          </columns>
        </relation>
        <metadata-records>
{meta}
        </metadata-records>
      </connection>
{fields}
{calcs}
      <layout dim-ordering='alphabetic' dim-percentage='0.5' measure-ordering='alphabetic' measure-percentage='0.4' show-structure='true' />
      <semantic-values>
        <semantic-value key='[Country].[Name]' value='&quot;United States&quot;' />
      </semantic-values>
    </datasource>"""


class Sheet:
    def __init__(self, name, ds, rows='', cols='', mark='Automatic', color=None, size=None, text=None, detail=(), tooltip=(),
                 palette=None, gradient=None, title=None, pages=None, sorts=(), filters=(), labels=False, fixed_axes=(),
                 size_fixed=None, opacity=None, stack=True, hide_header_fields=()):
        self.__dict__.update(locals()); del self.__dict__['self']

    def deps(self):
        """Every field instance used by the sheet, so <datasource-dependencies> is complete."""
        ds = self.ds; used = set()
        for expr in [self.rows, self.cols, self.color, self.size, self.text, self.pages, *self.detail, *self.tooltip, *[s[0] for s in self.sorts], *[s[1] for s in self.sorts], *[f[0] for f in self.filters]]:
            if expr: used.update(re.findall(r'\[federated\.[a-z0-9]+\]\.\[[^\]]+\]', expr))
        return sorted(used)

    def xml(self):
        ds = self.ds; refs = self.deps()
        base_cols = {}; insts = []
        for r in refs:
            m = re.match(r'\[(federated\.[a-z0-9]+)\]\.\[(\w+):(.+):(\w+)\]', r)
            if not m: continue
            agg, field, kind = m.group(2), m.group(3), m.group(4)
            dt, role = ds.types[field]
            base_cols[field] = f"            <column datatype='{dt}' name='[{esc(field)}]' role='{role}' type='{'nominal' if dt=='string' else ('ordinal' if role=='dimension' else 'quantitative')}' />"
            deriv = {'none': 'None', 'sum': 'Sum', 'avg': 'Avg', 'min': 'Min', 'max': 'Max', 'cnt': 'Count', 'attr': 'Attr'}[agg]
            insts.append(f"            <column-instance column='[{esc(field)}]' derivation='{deriv}' name='[{agg}:{esc(field)}:{kind}]' pivot='key' type='{'nominal' if kind=='nk' else ('ordinal' if kind=='ok' else 'quantitative')}' />")
        enc = []
        if self.color: enc.append(f"              <color column='{self.color}' />")
        if self.size: enc.append(f"              <size column='{self.size}' />")
        if self.text: enc.append(f"              <text column='{self.text}' />")
        for d in self.detail: enc.append(f"              <lod column='{d}' />")
        for t in self.tooltip: enc.append(f"              <tooltip column='{t}' />")
        encodings = ("            <encodings>\n" + '\n'.join(enc) + "\n            </encodings>") if enc else ''
        mstyle = []
        if self.labels: mstyle.append("                <format attr='mark-labels-show' value='true' />")
        if self.size_fixed is not None: mstyle.append(f"                <format attr='size' value='{self.size_fixed}' />")
        if self.opacity is not None: mstyle.append(f"                <format attr='mark-transparency' value='{self.opacity}' />")
        if self.palette:   # (field_ref, {member: hex})
            maps = '\n'.join(f"                  <map to='{c}'>\n                    <bucket>&quot;{esc(k)}&quot;</bucket>\n                  </map>" for k, c in self.palette[1].items())
            mstyle.append(f"                <encoding attr='color' field='{self.palette[0]}' type='palette'>\n{maps}\n                </encoding>")
        if self.gradient:  # (field_ref, [hex,...], (min,max)) -> color stops at data values
            f, colors, rng = self.gradient
            mn, mx = rng
            vals = [mn + (mx - mn) * i / (len(colors) - 1) for i in range(len(colors))]
            stops = '\n'.join(f"                  <map to='{c}'>\n                    <bucket>{v}</bucket>\n                  </map>" for v, c in zip(vals, colors))
            mstyle.append(f"                <encoding attr='color' field='{f}' type='interpolated'>\n{stops}\n                </encoding>")
        pane_style = ("            <style>\n              <style-rule element='mark'>\n" + '\n'.join(mstyle) + "\n              </style-rule>\n            </style>") if mstyle else ''
        sorts = '\n'.join(f"          <sort class='computed' column='{c}' direction='{d}' using='{u}' />" for c, u, d in self.sorts)
        filters = '\n'.join(f"""          <filter class='categorical' column='{c}'>
            <groupfilter function='member' level='{c.split('.')[-1]}' member='{esc(v)}' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />
          </filter>""" for c, v in self.filters)
        axes = '\n'.join(f"            <encoding attr='space' class='0' field='{f}' field-type='quantitative' max='{mx}' min='{mn}' range-type='fixed' scope='{sc}' type='space' />" for f, mn, mx, sc in self.fixed_axes)
        axes_rule = f"          <style-rule element='axis'>\n{axes}\n          </style-rule>\n" if axes else ''
        hide = ''.join(f"            <format attr='display' field='{f}' value='false' />\n" for f in self.hide_header_fields)
        header_rule = f"          <style-rule element='header'>\n{hide}          </style-rule>\n" if hide else ''
        pages = f"        <pages>{self.pages}</pages>\n" if self.pages else ''
        title = self.title or '<Sheet Name>'
        return f"""    <worksheet name='{esc(self.name)}'>
      <layout-options>
        <title>
          <formatted-text>
            <run bold='true' fontcolor='#f0f0f0' fontsize='14'>{esc(title)}</run>
          </formatted-text>
        </title>
      </layout-options>
      <table>
        <view>
          <datasources>
            <datasource caption='{esc(ds.caption)}' name='{ds.name}' />
          </datasources>
          <datasource-dependencies datasource='{ds.name}'>
{chr(10).join(base_cols.values())}
{chr(10).join(insts)}
          </datasource-dependencies>
{filters}
{sorts}
          <aggregation value='true' />
        </view>
        <style>
{axes_rule}{header_rule}          <style-rule element='worksheet'>
            <format attr='color' value='#f0f0f0' />
          </style-rule>
          <style-rule element='pane'>
            <format attr='background-color' value='#00000000' />
            <format attr='border-style' value='none' />
          </style-rule>
          <style-rule element='header'>
            <format attr='background-color' value='#00000000' />
            <format attr='color' value='#d8d8d8' />
          </style-rule>
          <style-rule element='table'>
            <format attr='background-color' value='#00000000' />
          </style-rule>
          <style-rule element='gridline'>
            <format attr='line-visibility' value='off' />
          </style-rule>
          <style-rule element='zeroline'>
            <format attr='stroke-color' value='#555555' />
          </style-rule>
          <style-rule element='axis'>
            <format attr='color' value='#c8c8c8' />
            <format attr='line-visibility' value='off' />
          </style-rule>
          <style-rule element='label'>
            <format attr='color' value='#f0f0f0' />
          </style-rule>
        </style>
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view>
              <breakdown value='auto' />
            </view>
            <mark class='{self.mark}' />
{encodings}
{pane_style}
          </pane>
        </panes>
{pages}        <rows>{self.rows}</rows>
        <cols>{self.cols}</cols>
      </table>
      <simple-id uuid='{uid()}' />
    </worksheet>"""


class Dashboard:
    """zones: list of dicts {kind: sheet|text|image, name|text|image, x,y,w,h in 0..100 (percent)}"""
    def __init__(self, name, zones, width=1400, height=900, bg='#121212'):
        self.name, self.zones, self.width, self.height, self.bg = name, zones, width, height, bg
    def xml(self):
        out = []; zid = 10
        for z in self.zones:
            zid += 1
            x, y, w, h = (int(z[k] * 1000) for k in ('x', 'y', 'w', 'h'))
            style = "              <zone-style>\n                <format attr='border-style' value='none' />\n                <format attr='margin' value='4' />\n              </zone-style>"
            if z['kind'] == 'sheet':
                out.append(f"          <zone h='{h}' id='{zid}' name='{esc(z['name'])}' w='{w}' x='{x}' y='{y}'>\n{style}\n          </zone>")
            elif z['kind'] == 'text':
                runs = ''.join(f"<run bold='{'true' if r.get('bold') else 'false'}' fontcolor='{r.get('color','#f0f0f0')}' fontname='{r.get('font','Tableau Book')}' fontsize='{r.get('size',12)}'>{esc(r['t'])}</run>" for r in z['runs'])
                out.append(f"          <zone forceUpdate='true' h='{h}' id='{zid}' type-v2='text' w='{w}' x='{x}' y='{y}'>\n            <formatted-text>\n              {runs}\n            </formatted-text>\n{style}\n          </zone>")
            elif z['kind'] == 'image':
                out.append(f"          <zone h='{h}' id='{zid}' is-centered='0' is-scaled='1' param='{esc(z['image'])}' type-v2='bitmap' w='{w}' x='{x}' y='{y}'>\n{style}\n          </zone>")
        return f"""    <dashboard enable-sort-zone-taborder='true' name='{esc(self.name)}'>
      <style>
        <style-rule element='table'>
          <format attr='background-color' value='{self.bg}' />
        </style-rule>
      </style>
      <size maxheight='{self.height}' maxwidth='{self.width}' minheight='{self.height}' minwidth='{self.width}' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='{zid+1}' type-v2='layout-basic' w='100000' x='0' y='0'>
{chr(10).join(out)}
          <zone-style>
            <format attr='border-color' value='#000000' />
            <format attr='border-style' value='none' />
            <format attr='border-width' value='0' />
            <format attr='margin' value='8' />
          </zone-style>
        </zone>
      </zones>
      <simple-id uuid='{uid()}' />
    </dashboard>"""


def workbook_xml(datasources, sheets, dashboards):
    ds = '\n'.join(d.xml() for d in datasources)
    ws = '\n'.join(s.xml() for s in sheets)
    db = '\n'.join(d.xml() for d in dashboards)
    wins = '\n'.join(f"""    <window class='dashboard' {'maximized=' + chr(39) + 'true' + chr(39) if i == 0 else ''} name='{esc(d.name)}'>
      <viewpoints>
{chr(10).join(f"        <viewpoint name='{esc(z['name'])}' />" for z in d.zones if z['kind']=='sheet')}
      </viewpoints>
      <active id='-1' />
      <simple-id uuid='{uid()}' />
    </window>""" for i, d in enumerate(dashboards))
    wins += '\n' + '\n'.join(f"""    <window class='worksheet' name='{esc(s.name)}'>
      <cards>
        <edge name='left'>
          <strip size='160'>
            <card type='pages' />
            <card type='filters' />
            <card type='marks' />
          </strip>
        </edge>
        <edge name='top'>
          <strip size='2147483647'>
            <card type='columns' />
          </strip>
          <strip size='2147483647'>
            <card type='rows' />
          </strip>
          <strip size='31'>
            <card type='title' />
          </strip>
        </edge>
      </cards>
      <simple-id uuid='{uid()}' />
    </window>""" for s in sheets)
    return f"""<?xml version='1.0' encoding='utf-8' ?>

<workbook locale='en_US' original-version='18.1' source-build='2025.1.0 (20251.25.0402.1004)' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>
    <AnimationOnByDefault />
    <IntuitiveSorting />
    <IntuitiveSorting_SP2 />
    <MarkAnimation />
    <ObjectModelEncapsulateLegacy />
    <ObjectModelTableType />
    <SchemaViewerObjectModel />
    <SheetIdentifierTracking />
    <SortTagCleanup />
    <WindowsPersistSimpleIdentifiers />
    <WorksheetBackgroundTransparency />
    <ZoneBackgroundTransparency />
  </document-format-change-manifest>
  <preferences>
    <preference name='ui.encoding.shelf.height' value='24' />
    <preference name='ui.shelf.height' value='26' />
  </preferences>
  <datasources>
{ds}
  </datasources>
  <worksheets>
{ws}
  </worksheets>
  <dashboards>
{db}
  </dashboards>
  <windows source-height='30'>
{wins}
  </windows>
</workbook>
"""


def write_csv(path, rows, fieldnames):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, '') for k in fieldnames})


def package(twb_path, data_files, image_files=()):
    """Zip a .twbx: the .twb at the root, data under Data/<folder>/, images under Image/."""
    twb_path = pathlib.Path(twb_path); out = twb_path.with_suffix('.twbx')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(twb_path, twb_path.name)
        for arc, src in data_files: z.write(src, arc)
        for arc, src in image_files: z.write(src, arc)
    return out
