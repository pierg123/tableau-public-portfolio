# Build notes: recreating the examples in Tableau

Each dashboard carries its own "How to build these in Tableau" panel. This file holds the shared pieces: the design systems, the data models, and the recipes that several of the charts reuse.

## Design systems for the public-data set

Each dashboard has its own theme so they read as separate portfolio pieces. All were checked with the palette validator on their own dark surface. The three policy dashboards each have a full build spec beside this file: `federal-ai.md`, `nj-work.md`, `nj-spend.md`.

| Dashboard | Surface | Panel | Accent | Categorical / ramp |
|---|---|---|---|---|
| The County Line (health) | `#121a1f` | `#182329` | teal `#22a3b3`, highlight coral `#e06c75`, median tick gold `#c98d22` | sequential `#163b47 → #22a3b3 → #9cf0f7` |
| The Steam Flood (gaming) | `#0e0b14` | `#161222` | violet `#a66ef5` | genres: `#a66ef5 #1fb886 #e8782a #3d8ee6 #e05a9c`, Other `#5a5470`; ramp `#241c3a → #a66ef5 → #f1e6ff` |
| Vertical America (climbing) | `#1c1510` | `#241c15` | orange `#df7a2c` | sport `#df7a2c`, trad `#3b9ad6`, boulder `#78a52e`, top-rope `#c86ab9`, alpine `#b89a1e`; diverging blue → `#5a5048` → orange |
| The Long Game (economics) | `#0f1626` | `#15202f` | gold `#c98d22` | continents: Africa `#c98d22`, Americas `#4f9ee8`, Asia `#e25d5a`, Europe `#9b7fe8`, Oceania `#1fae8f`; growth stripes `#4f9ee8 → #2a3b52 → #e25d5a` clamped at ±25% |
| Where Washington Uses AI (federal AI) | `#0c0e22` | `#14172f` | lime `#c3ee52` text, `#86ae1c` marks | impact: rights `#3d8fe0`, safety `#cb8418`, both `#dc4f93`, not determined `#7c83ad`, neither `#4a5287`; answers yes `#86ae1c`, partial `#a9afd0`, no `#c9453a` |
| New Jersey at Work (labor) | `#0d1c14` | `#14281d` | green `#1e8f6a`, highlight amber `#d98324` (Morris County), losses violet `#9a78d8` | rate ramp `#2c6446 → #3d8258 → #5aa572 → #8ac78d → #c9ebb5` |
| Who New Jersey Pays (purchasing) | `#1d2632` | `#273241` | copper `#cf8058`, highlight `#f0b08c` | agencies `#cf8058 #9a86ee #dd6688 #4a9be0 #86a83a #3fa7c4 #b8982a #3aa98a`, Other `#6f7f94`; ramp `#7d5544 → #a96f53 → #d98d65 → #f8d5b8` |

Fonts used on the pages (swap for Tableau-safe ones unless the title is an image): Fraunces, Space Grotesk, Archivo Black, Playfair Display, Bricolage Grotesque, Zilla Slab for titles; Source Sans 3, Inter, Archivo, IBM Plex Sans, Public Sans for body.

## Shared recipes for the public-data set

- **Tile grid map**: `assets/state_tile_positions.csv` (State, Col, Row). Col on Columns, Row on Rows (both discrete, Row sorted descending), Square mark. Blank the headers. The same file drives both the health and climbing tile maps.
- **Sparkline inside a tile**: a second sheet with the same Col/Row headers and Year/Value inside each cell, Line mark, independent axis ranges, floated over the squares with a transparent background. Or one sheet: Square as a Gantt behind the line on a dual axis.
- **Bar chart race / Gapminder**: Year on the Pages shelf, Format → Animations on, show the page control with autoplay. `RANK_UNIQUE` on Rows for the race.
- **Growth stripes**: Square mark, Year on Columns, Country on Rows, diverging color on a `LOOKUP`-based growth calc with the ends clamped at ±25%.
- **Streamgraph**: a 100% stacked area is the native equivalent; the symmetric "wiggle" needs a centered-baseline calc (see the gaming example's note).
- **Chord / sankey / radial**: densified polygons from a scaffold table; see the tournament set below for the full recipe.

---

## Earlier set: Decimation Cup 3 (tournament workbook)


## Design system

| Token | Value | Tableau use |
|---|---|---|
| Background | `#1b1712` | Dashboard shading |
| Panel | `#231d17`, 1px border `#3d3328`, 14px radius | Container background + border (radius only via background image, see `assets/backgrounds`) |
| Text | `#f1e7d2` body, `#b7a98c` secondary | Format > Font |
| Accent | `#c98d22` gold, `#e8b84a` highlight gold | Titles, KPI numbers, reference lines |
| Win / Loss | `#1fae8f` / `#e25d5a` | W/L color legend |
| Group palette | A `#c98d22`, B `#3d8ee6`, C `#e25d5a`, D `#1fae8f`, E `#9b7fe8` | Manual color legend on Group |
| Sequential ramp | `#3a2d1a` to `#e8b84a` | Custom diverging-off, 2-stop ramp in Edit Colors |

The categorical set was checked for color-blind separation on the dark surface (adjacent pairs pass; the 6-color set is not meant for scatter plots, where only gold, blue and red should appear together). Heads use Cinzel, body uses Source Sans 3; on Tableau Public use Georgia and Tableau Book unless the title is a static image.

Save the palette as a Tableau preference file (`Preferences.tps` in *My Tableau Repository*):

```xml
<?xml version='1.0'?>
<workbook>
  <preferences>
    <color-palette name="Portfolio Groups" type="regular">
      <color>#c98d22</color><color>#3d8ee6</color><color>#e25d5a</color><color>#1fae8f</color><color>#9b7fe8</color><color>#c54f8f</color>
    </color-palette>
    <color-palette name="Portfolio Win Loss" type="regular">
      <color>#1fae8f</color><color>#e25d5a</color>
    </color-palette>
    <color-palette name="Portfolio Gold" type="ordered-sequential">
      <color>#3a2d1a</color><color>#e8b84a</color>
    </color-palette>
  </preferences>
</workbook>
```

## Data model

`prep/build_data.py` produces `dashboards/dc3.json`, but the same shapes work as Tableau data sources. Use `data/decimation-cup-3/*.csv`:

- `matches.csv` (one row per game) is the fact table. Relate `players.csv` twice (as Player A and Player B) or, better, unpivot to the long `record.csv` (one row per player per game) which is what every player-level chart wants.
- Player names are inconsistent between sheets (Baggy / lelegion.baggypants, Jugger42 / JuGGer42, FJ5589 / fj5589, Crystella / Crystella/Siilf, Greatestwarlord / GreatestWarlord). The alias map in `prep/build_data.py` is the fix; in Tableau do it with a `CASE` calc or a lookup table.
- 61 games have no civ recorded (`-`), 57 have no map, and three Grand Finals rows were never played. Filter on a boolean `Recorded` field rather than deleting the rows, so game counts stay honest.
- `maps.csv` disagrees with `matches.csv` for Copenhagen (9 picks vs 34 games). Decide which sheet is the source of truth before publishing.

## Shared recipes

### Densification scaffold
Several charts (chord, sankey, sunburst, radar) need more points than rows. Make a one-column table `scaffold.csv` with `T` = 0, 1, 2 ... 100 and join it with a join calculation (`1 = 1`) to the aggregate you are drawing. Then every mark position is a calc of `T`.

### Polar coordinates
`Angle = 2 * PI() * [Position] / [Total]`, `X = [Radius] * SIN([Angle])`, `Y = [Radius] * COS([Angle])`. Fix both axes to the same range, hide them, and set the sheet to a square size so circles stay round.

### Sigmoid for sankey ribbons
`1 / (1 + EXP(6 - 12 * [T]/100))` gives the S-curve between two stacked positions.

### Streak table calc
`IF [W/L] = LOOKUP([W/L], -1) THEN PREVIOUS_VALUE(0) + 1 ELSE 1 END`, computed along Game# within Player.

### Rank by stage (bump chart)
`RANK_UNIQUE(SUM([Wins]))` with Compute Using set to Civ, and Stage on Columns as a discrete sorted field (Groups, Top 8, Grand Finals). Reverse the axis.

### Custom shapes
Copy `assets/shapes/portfolio-hex` and `assets/shapes/portfolio-rings` into *My Tableau Repository/Shapes*. The white hexagon takes color from the Color shelf; the rings are keyed to win rate rounded to the nearest 10% (`ring_070.png` is 70%).

### Backgrounds
`assets/backgrounds/dark_leather_dashboard_1600x900.png` is a dashboard-sized background with a header band and four panel wells; drop it in as an Image object sent to the back, then float the sheets with transparent backgrounds over the wells.
