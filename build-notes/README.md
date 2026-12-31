# Build notes: recreating the four examples in Tableau

Each dashboard carries its own "How to build these in Tableau" panel. This file holds the shared pieces: the design system, the data model, and the recipes that several of the charts reuse.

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
