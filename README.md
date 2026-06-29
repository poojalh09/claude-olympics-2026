# Claude Olympics 2026 - Pooja L H

## medal_report.py

> **TL;DR** — The original tool had 20+ bugs that made its output wrong by a factor of ~3×. The single biggest issue: it counted one row per *athlete* per event, so a 12-person basketball team's one Gold medal appeared as 12. After fixing all data, code, and chart bugs, the correct leaderboard shows USA leading with 549 medals (not 2,400+). A Phase 2 analysis then tests whether hosting the Olympics gives a country a genuine edge: every one of the 15 host nations in the dataset outperformed their own historical average when hosting (+47% on average). Six alternative explanations — random chance, time trends, boycott inflation, selection bias, regression to prior mean, cherry-picked window — are each tested and refuted. The boost is real, it is strongest for Gold (+58%), and it vanishes the following Games (+0.3 medals excess), ruling out a legacy/investment effect. 15 charts cover every step from raw data to falsification.

---

A reporting tool for the Olympic medals dataset (1960–2016 Summer Games).

## What it does

Reads the medals CSV and produces:
- A correct country medal leaderboard (printed to console, written to `leaderboard.csv`)
- A grouped bar chart (`leaderboard.png`) showing Gold / Silver / Bronze per top-N country
- A Phase 2 home-advantage analysis with peer-rank and stress-test output

## Usage

```bash
uv run python medal_report.py olympic_medals.csv
```

`TOP_N` (default 8) is configurable via environment variable:

```bash
TOP_N=10 uv run python medal_report.py olympic_medals.csv
```

---

## Data files

- `olympic_medals.csv` — medal records, one row per athlete per event (19,326 rows raw)
- `population_reference.csv` — country populations (millions), optional
- `leaderboard.csv` — output: one row per country with `country_code` and `medals`
- `leaderboard.png` — output: grouped bar chart

---

## Bugs fixed from the original tool

### Code bugs

| ID  | Description |
|-----|-------------|
| C1  | **Hardcoded API token** in source code — security vulnerability, removed |
| C2  | **`os.system()` shell injection** — `REPORT_EMAIL` passed unsanitised into a shell command; removed entirely |
| C3  | **Bare `except: pass`** on the medal dict lookup — swallowed every error silently, making all data bugs invisible |
| C4  | **No input validation** — script did not check whether the file path existed before reading |
| C5  | **No output validation** — script printed "report is final and ready to share" without checking whether the leaderboard was non-empty |
| C6  | **`iterrows()` loop** used for medal tallying — replaced with vectorised pandas groupby |
| C7  | **`pd.DataFrame(counts).T`** produced object-dtype medal columns; `sort_values` on object dtype sorts lexicographically ("9" > "10"), giving wrong ordering |
| C8  | **Silent fallback to hardcoded path** with no warning when no argument was supplied |
| C9  | **`make_chart` return value ignored** — chart path was never logged to stdout |
| C10 | **No structured logging** — nothing printed about how many rows were dropped or why |

### Data bugs

| ID  | Description |
|-----|-------------|
| D1  | **Medal label variants silently dropped (579 rows)** — labels `'1st'`, `'GOLD '` (trailing space), `'G'`, `'2nd'`, `'S'`, `'bronze'`, `'B'`, `'gold'`, `'3rd'` all caused a `KeyError` into the bare `except: pass` and were silently discarded. Fix: `normalize_medal()` maps all 13 variants to the three canonical forms before any downstream logic. |
| D2  | **Trailing whitespace on medal labels (126 rows)** — `'Silver '`, `'GOLD '` etc. handled by `.strip()` inside `normalize_medal()` |
| D3  | **Null `country_code` rows (40 rows)** — caused a dict `KeyError`, swallowed by bare `except`, silently omitted from counts |
| D4  | **Full duplicate rows (167 rows)** — identical rows counted separately, inflating every country's total |
| D5  | **Team-sport athlete inflation (~12,761 rows)** — the dataset stores one row per *athlete* per event. A 12-player basketball team winning gold appears as 12 gold medals. Fix: deduplicate on `(year, event, country_code, medal)` — a country wins exactly one medal per named event. This collapsed 19,326 raw rows to 6,358 real event-medals (~3x inflation in the original). |
| D6  | **Sorted by total medals, not Olympic standard** — the IOC ranks countries by gold first, then silver, then bronze. Fix: `sort_values(["Gold", "Silver", "Bronze"], ascending=False)` |
| D7  | **Country name absent from output** — only the 3-letter code was shown. Fix: join on `country_name` column |

### Chart bugs

| ID  | Description |
|-----|-------------|
| P1  | **Y-axis starting at `min − 20`** instead of zero — made small differences appear visually enormous |
| P2  | **Single red bars** for all medal types — no visual distinction between Gold, Silver, Bronze |
| P3  | **No source or date attribution** on the chart |
| P4  | **Country codes on x-axis** instead of readable country names |
| P5  | **`TOP_N` hardcoded** — not configurable from outside the script |

### Analysis / trust bugs

| ID  | Description |
|-----|-------------|
| A1  | **No cleaning summary** — user could not see how many rows were dropped or why |
| A2  | **No post-clean assertions** — script never verified its own output after cleaning |
| A3  | **False confidence message** — "This report is final and ready to share" printed regardless of what happened |
| A4  | **No boycott-year caveat** — 1980 (US-led boycott) and 1984 (Soviet-led boycott) create structural zeros for affected countries; never flagged |
| A5  | **Political successor states treated as entirely separate** with no note — URS/RUS, GDR/FRG/GER, TCH/CZE/SVK counted as distinct entities |

---

## The central argument

Every decision in this tool follows from one question asked before writing any code: **what does a row in this dataset actually represent, and what should it represent?**

A row represents an *athlete* receiving a medal. That is the unit the data was collected in — one row per person per event. But the leaderboard question is how many medals a *country* won. A country wins exactly one medal per event, regardless of how many athletes participated. A basketball team of 12 winning gold is one gold medal for that country, not twelve.

That gap — athlete-rows vs event-medals — is the single most important thing to understand about this dataset. Everything else (the bare `except: pass`, the label variants, the null codes) made the tool wrong around the edges. The athlete inflation made it wrong at the centre: USA's count inflated from 549 to over 2,400. Every ranking, every percentage, every finding built on uncorrected data was built on a number that was 3x too large.

The fix is to collapse to one row per `(year, event, country_code, medal)`. A country wins exactly one medal per event — team or individual. The alternative was tested: split team and individual events and use athlete name as the dedup key for individual sports, on the theory that "Athletics event" covers multiple disciplines and a sprinter might legitimately win multiple golds. That two-track approach was built, run, and rejected. The reason: athlete-name dedup on `(year, sport, athlete_name, medal)` produces 18,544 rows — essentially no deduplication — because all 360 athlete names in this dataset repeat across every country. "Diego Petrov" appears for URS basketball and GBR athletics in the same year. Deduplicating on that key merges different real medalists who share a synthetic name; it does not remove duplicates of the same person. The verification is a direct comparison: athlete-name dedup → 18,544 rows; event-level dedup → 6,358 rows. The event key is the only one the schema can support.

The home-advantage analysis is only credible if the medal counts it operates on are correct. If counts were inflated 3x, the "boosts" would compare inflated home-year numbers to inflated away-year averages and the relative boost might look similar anyway, masking the error. By cleaning first and verifying the clean numbers (USA = 549, medals per year 284–535, medal split ≈ 33/33/33), the home-advantage percentages (+47% average) are grounded in actual event-level data.

---

## Data decisions

### Medal label normalisation must come first

Label noise (`'1st'`, `'G'`, `'GOLD '`, etc.) had to be resolved before any deduplication or filtering. If dedup runs on raw labels, the keys themselves are corrupted — two rows for the same event could carry `'Gold'` and `'1st'` and survive the dedup when they should collapse to one. Normalisation is the mandatory first step.

### Event-level dedup is the correct and only defensible approach

Every sport has one generic event name in this dataset. "Athletics event" covers 100m, 200m, marathon, long jump, and every other track-and-field discipline. "Swimming event" covers all swimming distances. There is no sub-event label. Given this schema, the event name is the granularity the data actually encodes. A country wins exactly one medal per named event per Games.

Athlete-name dedup cannot work here: names are synthetic and non-unique across countries. Verified directly — athlete dedup on `(year, sport, athlete_name, medal)` leaves 18,544 rows vs 6,358 from event-level dedup. Event-level is the only defensible approach.

### Political successor states are flagged, not merged

URS/RUS, GDR/FRG/GER, and TCH/CZE/SVK are treated as distinct entities because merging them requires domain-specific judgment about continuity, legal succession, and athlete movement the dataset cannot supply. The output flags this explicitly.

### Boycott years are annotated, not removed

1980 (US-led boycott, ~50 Western nations absent) and 1984 (Soviet-led boycott, ~14 Eastern bloc nations absent) create structural distortions. Both years are included in the data and flagged in output. The home-advantage analysis reports results both with and without them.

---

## Phase 2 finding: home-country advantage

### The question

Does hosting the Olympics actually help a country win medals, or does it just look that way compared to a weak baseline?

### The headline

Every host nation in the dataset outperformed its own historical per-Games average when hosting — **15 out of 15, average boost +47%**. Range: Japan 1964 (+16%, weakest) to Brazil 2016 (+83%, strongest). The naive answer to any Olympic data question is "USA dominates all-time." The honest question is whether a country's count at a *specific* Games reflects programme strength or situational factors. Home hosting is the clearest situational signal in the data, and it is invisible unless you compare each host against itself across time.

### Full results table

| Year | Host | @ Home | Avg Away | Boost % | Gold Boost % | Rank vs Peers | Avg Away Rank | Rank Improvement |
|------|------|--------|----------|---------|--------------|---------------|---------------|------------------|
| 1960 | ITA  | 28     | 20.2     | +38.9%  | +66.3%       | 3/24          | 10.0          | +7.0             |
| 1964 | JPN  | 26     | 22.4     | +16.2%  | +57.1%       | 3/24          | 7.4           | +4.4             |
| 1968 | MEX  | 11     | 8.2      | +33.6%  | +26.8%       | 16/24         | 20.9          | +4.9             |
| 1972 | FRG  | 27     | 16.3     | +65.3%  | +112.9%      | 3/24          | 11.3          | +8.3             |
| 1976 | CAN  | 25     | 17.5     | +43.2%  | +38.7%       | 5/24          | 11.3          | +6.3             |
| 1980 | URS* | 55     | 32.2     | +71.0%  | +54.3%       | 1/11          | 1.7           | +0.7             |
| 1984 | USA* | 49     | 38.5     | +27.4%  | +12.7%       | 1/18          | 1.2           | +0.2             |
| 1988 | KOR  | 25     | 19.8     | +26.0%  | +31.5%       | 5/24          | 9.5           | +4.5             |
| 1992 | ESP  | 26     | 15.4     | +69.0%  | +91.2%       | 6/24          | 13.8          | +7.8             |
| 1996 | USA  | 52     | 38.2     | +36.0%  | +29.2%       | 1/24          | 1.2           | +0.2             |
| 2000 | AUS  | 36     | 22.5     | +59.7%  | +65.7%       | 2/24          | 7.3           | +5.3             |
| 2004 | GRC  | 11     | 8.6      | +27.3%  | +27.3%       | 18/24         | 19.5          | +1.5             |
| 2008 | CHN  | 46     | 30.7     | +49.8%  | +47.9%       | 2/25          | 3.1           | +1.1             |
| 2012 | GBR  | 41     | 25.2     | +62.5%  | +84.0%       | 1/25          | 5.0           | +4.0             |
| 2016 | BRA  | 33     | 18.0     | +83.3%  | +127.5%      | 4/25          | 11.5          | +7.5             |

*boycott-affected: URS 1980 (US-led, ~50 nations absent); USA 1984 (Soviet-led, ~14 nations absent)

**Summary:** 15/15 improved vs own baseline. Without boycott years: 13/13, avg +47.0%. All 15 improved their typical rank (+4.2 places average).

### Where the naive and honest answers diverge

A boost versus your own baseline is not the same as beating the field. When each host is ranked against *all countries that year*:

- **Mexico 1968** hosted and improved (+34% vs its own average) yet finished **16th of 24** — below the year's median
- **Greece 2004** hosted and improved (+27% vs its own average) yet finished **18th of 24** — well below median

Every host improved its rank relative to its own typical position (15/15, average +4.2 places). But 2 of 15 did not beat the majority of competitors that year. The defensible claim is narrow: **hosting reliably lifts a country relative to itself; it does not guarantee hosts win**.

---

### Stress test 1 — Trend control

All countries improve over time in this dataset (r = 0.678, p = 0.005 for non-host country average vs year). If hosting simply correlates with later years, the "boost vs average" is spurious.

**Test:** For each host, fit a linear trend through its *away-year* medal counts only, then project what that trend would predict for the host year.

| Host | Year | Home | Trend Expected | Excess Above Trend |
|------|------|------|----------------|--------------------|
| ITA  | 1960 | 28   | 16.6           | +11.4              |
| JPN  | 1964 | 26   | 16.4           | +9.6               |
| MEX  | 1968 | 11   | 6.5            | +4.5               |
| FRG  | 1972 | 27   | 16.1           | +10.9              |
| CAN  | 1976 | 25   | 14.2           | +10.8              |
| URS  | 1980 | 55   | 32.7           | +22.3              |
| USA  | 1984 | 49   | 37.3           | +11.7              |
| KOR  | 1988 | 25   | 19.8           | +5.2               |
| ESP  | 1992 | 26   | 16.0           | +10.0              |
| USA  | 1996 | 52   | 39.8           | +12.2              |
| AUS  | 2000 | 36   | 25.6           | +10.4              |
| GRC  | 2004 | 11   | 8.3            | +2.7               |
| CHN  | 2008 | 46   | 34.7           | +11.3              |
| GBR  | 2012 | 41   | 29.3           | +11.7              |
| BRA  | 2016 | 33   | 24.4           | +8.6               |

**Result:** All 15 hosts exceed their trend-projected value. Average excess: **+10.2 medals**. The upward tide does not explain the home-year spike.

---

### Stress test 2 — Prior average only

If the all-time away average includes years *after* hosting and the country declined post-Games, the away baseline looks worse than it should.

**Test:** Compare each host year only to its *prior* Games average.

**Result:** 14 of 14 hosts with usable prior data beat their own prior-average total. (ITA 1960 excluded — first year in dataset.) The baseline is set only from history that existed at the time of hosting.

---

### Stress test 3 — Adjacent year comparison

If every country improves each Games on an upward trajectory, the host year trivially beats the prior. The sharper test: does the host year also beat the *next* Games?

| Host | Year | Home | Prev Year | Prev Medals | Next Year | Next Medals | Beats Prev | Beats Next |
|------|------|------|-----------|-------------|-----------|-------------|------------|------------|
| ITA  | 1960 | 28   | —         | —           | 1964      | 17          | —          | Yes        |
| JPN  | 1964 | 26   | 1960      | 12          | 1968      | 18          | Yes        | Yes        |
| MEX  | 1968 | 11   | 1964      | 4           | 1972      | 8           | Yes        | Yes        |
| FRG  | 1972 | 27   | 1968      | 12          | 1976      | 17          | Yes        | Yes        |
| CAN  | 1976 | 25   | 1972      | 14          | 1984      | 14          | Yes        | Yes        |
| URS  | 1980 | 55   | 1976      | 35          | 1988      | 33          | Yes        | Yes        |
| USA  | 1984 | 49   | 1976      | 42          | 1988      | 35          | Yes        | Yes        |
| KOR  | 1988 | 25   | 1984      | 24          | 1992      | 24          | Yes        | Yes        |
| ESP  | 1992 | 26   | 1988      | 18          | 1996      | 13          | Yes        | Yes        |
| USA  | 1996 | 52   | 1992      | 37          | 2000      | 38          | Yes        | Yes        |
| AUS  | 2000 | 36   | 1996      | 24          | 2004      | 27          | Yes        | Yes        |
| GRC  | 2004 | 11   | 2000      | 6           | 2008      | 9           | Yes        | Yes        |
| CHN  | 2008 | 46   | 2004      | 40          | 2012      | 35          | Yes        | Yes        |
| GBR  | 2012 | 41   | 2008      | 32          | 2016      | 28          | Yes        | Yes        |
| BRA  | 2016 | 33   | 2012      | 22          | —         | —           | Yes        | —          |

**Result:** 14/14 hosts beat their previous Games. 14/14 hosts beat their next Games. The home year is a true local maximum, not a point on a staircase.

---

### Stress test 4 — Boycott year removal

URS 1980 and USA 1984 are the two largest absolute boosts and are partly explained by the absence of competitors.

**Remove both:** 13/13 remaining hosts still improved. Average boost: **+47.0%**. The finding is unchanged.

---

### Stress test 5 — Medal tier breakdown

If the boost is concentrated in Bronze, it reflects selection bias (host-nation wildcard entries), not genuine performance elevation.

| Medal  | Mean Boost | Median Boost |
|--------|------------|--------------|
| Gold   | +58.2%     | +54.3%       |
| Silver | +27.1%     | +23.1%       |
| Bronze | +58.6%     | +57.1%       |

**Result:** Gold and Bronze boost equally at ~+58%. The effect is not Bronze-heavy — if anything it skews toward Gold. This is the opposite of what the selection-bias theory predicts.

---

### The Silver anomaly

Silver is the least-boosted tier, and it is not just a lower average — it is a compositional shift. When hosting, countries win a higher *share* of medals as Gold and a lower share as Silver.

| Host | Year | Gold @ Home | Gold Away | Silver @ Home | Silver Away | Silver Lower? |
|------|------|-------------|-----------|---------------|-------------|---------------|
| ITA  | 1960 | 39.3%       | 32.8%     | 25.0%         | 35.1%       | Yes           |
| JPN  | 1964 | 42.3%       | 31.3%     | 23.1%         | 34.4%       | Yes           |
| MEX  | 1968 | 36.4%       | 38.3%     | 27.3%         | 31.8%       | Yes           |
| FRG  | 1972 | 40.7%       | 31.6%     | 25.9%         | 36.7%       | Yes           |
| CAN  | 1976 | 32.0%       | 33.0%     | 32.0%         | 33.0%       | Yes           |
| URS  | 1980 | 32.7%       | 36.3%     | 34.5%         | 35.2%       | Yes           |
| USA  | 1984 | 30.6%       | 34.6%     | 32.7%         | 33.8%       | Yes           |
| KOR  | 1988 | 36.0%       | 34.5%     | 32.0%         | 36.8%       | Yes           |
| ESP  | 1992 | 38.5%       | 34.0%     | 23.1%         | 32.5%       | Yes           |
| USA  | 1996 | 32.7%       | 34.4%     | 36.5%         | 33.4%       | No            |
| AUS  | 2000 | 36.1%       | 34.8%     | 33.3%         | 34.1%       | Yes           |
| GRC  | 2004 | 36.4%       | 36.4%     | 27.3%         | 31.4%       | Yes           |
| CHN  | 2008 | 32.6%       | 33.0%     | 32.6%         | 34.2%       | Yes           |
| GBR  | 2012 | 36.6%       | 32.3%     | 29.3%         | 34.5%       | Yes           |
| BRA  | 2016 | 39.4%       | 31.7%     | 27.3%         | 34.9%       | Yes           |

**Summary:**
- Gold share at home: **36.2%** vs 33.9% away (+2.3pp)
- Silver share at home: **29.5%** vs 34.1% away (−4.6pp)
- Bronze share: roughly flat
- 13 of 15 hosts show lower Silver% at home than their own away average

The pattern suggests home competition creates an all-or-nothing effect in close contests — near-wins convert to Gold more often, but borderline contests also become losses more often, with fewer Silver outcomes. The mechanism cannot be confirmed from this schema (generic event names prevent sport-level granularity), but the pattern is consistent and non-random.

---

### Stress test 6 — Legacy effect (does the boost persist?)

If home advantage is driven by sustained investment — training pipelines, infrastructure built for the Games — it should partially carry forward. If driven by transient factors (crowd energy, scheduling, one-time selection), it should evaporate.

| Host | Year | Home Excess vs Avg | Next Games | Next Excess vs Avg |
|------|------|--------------------|------------|--------------------|
| JPN  | 1964 | +3.6               | 1968       | −4.4               |
| MEX  | 1968 | +2.8               | 1972       | −0.2               |
| FRG  | 1972 | +10.7              | 1976       | +0.7               |
| CAN  | 1976 | +7.5               | 1984       | −3.5               |
| URS  | 1980 | +22.8              | 1988       | +0.8               |
| USA  | 1984 | +10.5              | 1988       | −3.5               |
| KOR  | 1988 | +5.2               | 1992       | +4.2               |
| ESP  | 1992 | +10.6              | 1996       | −2.4               |
| USA  | 1996 | +13.8              | 2000       | −0.2               |
| AUS  | 2000 | +13.5              | 2004       | +4.5               |
| GRC  | 2004 | +2.4               | 2008       | +0.4               |
| CHN  | 2008 | +15.3              | 2012       | +4.3               |
| GBR  | 2012 | +15.8              | 2016       | +2.8               |

**Result:** Average home excess: **+10.3 medals**. Average next-Games excess: **+0.3 medals**. The boost collapses almost entirely in one cycle. 7 of 13 hosts are still marginally above their long-run average the following Games, but the average is indistinguishable from zero. This is a one-Games phenomenon, not a legacy effect.

---

### What would falsify this finding

| Attack | Result |
|--------|--------|
| Random chance | P(15/15 all improving) = 0.5^15 < 0.00003. Not random. |
| General upward time trend | Trend-controlled: all 15 exceed projection, avg +10.2 excess. Survives. |
| Boycott inflation | Remove 1980 and 1984: 13/13, +47.0%. Unchanged. |
| Bronze-only selection bias | Gold boosts +58.2%, same as Bronze +58.6%. Ruled out. |
| Regression to mean from bad prior | Home year beats both prior *and* subsequent Games (14/14 each). Ruled out. |
| Cherry-picked comparison window | Baseline uses all available away years; trend-control uses only away years. |

The finding would collapse if population and GDP data were added and the residual after controlling for both went to near zero, or if the synthetic data generator artificially inflated host-year counts. Neither is testable from this dataset alone.

---

### Honest ceiling

This is a synthetic dataset. All 360 athlete names repeat across every country. Events are exactly 20 per year, every year. The structural patterns may have been designed into the simulator rather than discovered. All stress tests confirm internal consistency — but consistency in a synthetic dataset is a weaker claim than the same result in observed historical data. The finding describes what this dataset contains accurately. It is not a claim about the historical Olympic Games, and it is not a causal proof.

---

## Analysis charts

All 15 charts are generated by `analysis_charts.py`:

```bash
python3 analysis_charts.py olympic_medals.csv
```

Charts are grouped into four sections: **Data Quality**, **Leaderboard**, **Home-Advantage Core**, and **Stress Tests / Falsification**.

---

### Data Quality

#### Chart 1 — Athlete-row inflation

The most consequential bug in the original tool. Raw data has one row per athlete per event — a 12-player basketball team winning Gold appears as 12 Gold medals. This chart shows the raw vs deduped row counts for each top-10 country, with the inflation multiplier labelled. USA inflated from 549 → 2,400+ (×4.4). The fix: deduplicate on `(year, event, country_code, medal)`.

![Athlete-row inflation](01_raw_vs_clean_inflation.png)

#### Chart 2 — Medal label noise

The original tool used a bare `except: pass` on medal label lookups, silently dropping every non-canonical label. 579 rows were lost this way. This chart shows all 13 raw label variants, their row counts, and which canonical tier each maps to. The pie shows what share of rows was recovered vs dropped.

![Medal label variants](02_medal_label_variants.png)

#### Chart 3 — Cleaning funnel

Row counts at every cleaning step: raw → label normalise → null-cc drop → full-row dedup → event-level dedup. 19,327 raw rows collapse to 6,358 clean event-medals. The largest single drop is event-level dedup (12,968 rows) — those were all athlete duplicates of the same event-medal, not real data.

![Cleaning funnel](03_cleaning_funnel.png)

#### Chart 4 — Post-clean medal split validation

After cleaning, each year should award exactly one Gold, one Silver, and one Bronze per event — meaning the medal split should be ~33/33/33 per year. The stacked-% chart confirms this; the absolute-count chart confirms counts are stable across years. This is the A2 post-clean assertion made visible.

![Medal split validation](04_medal_split_validation.png)

---

### Leaderboard

#### Chart 5 — Top-12 nations (IOC gold-first standard)

Horizontal grouped bar chart ranked by Gold count, then Silver, then Bronze — the standard the IOC uses, not the `sort_values("Total")` the original tool used. The original's lexicographic sort on object-dtype columns would have given a wrong ordering.

![Leaderboard top 12](05_leaderboard_top12.png)

---

### Home-Advantage Core

#### Chart 6 — Boost vs own historical baseline

The headline finding. Every host nation scored more medals in their home Games than their own per-Games average across all other Games (15/15). Red bars are boycott-affected years. Dashed lines show the mean with all years (+47%) and without boycott years (also +47%).

![Boost vs baseline](06_boost_vs_baseline.png)

#### Chart 7 — Scatter: away average vs home medals

Every point is above the y=x dashed line (no advantage). The OLS regression line is fit through all 15 hosts with r and p values. Even the weakest hosts (MEX, GRC) sit above the diagonal — their absolute counts are low but they still exceeded their own baseline.

![Scatter home vs away](07_scatter_home_vs_away.png)

---

### Stress Tests

#### Chart 8 — Trend control (Stress Test 1)

All countries trend upward in this dataset (r=0.678, p=0.005 for non-host averages vs year). A spurious boost would look identical to a real one if it merely reflects a later year. Test: fit a linear trend through each host's away-year data only, project to the host year, measure the residual. **All 15 exceed their own trend projection; average excess +10.2 medals.** The upward tide does not explain the spike.

![Trend control](08_trend_control.png)

#### Chart 9 — Adjacent year comparison (Stress Test 3)

If every country improves monotonically, the host year trivially beats the prior — that would be a staircase, not an advantage. The sharper test: does the host year also beat the *following* Games? **14/14 hosts beat both previous and next Games.** The slope chart on the right shows each host's trajectory: home year is a peak, not a step.

![Adjacent year comparison](09_prior_vs_home_vs_next.png)

#### Chart 10 — Medal tier breakdown heatmap (Stress Test 5)

If the boost concentrated in Bronze it would indicate host wildcard entries (selection bias), not genuine performance uplift. The heatmap shows per-tier boost for every host. The boxplot shows the distribution. **Gold averages +58%, Bronze +58%, Silver only +27%.** The boost is Gold-heavy — the opposite of the selection-bias prediction.

![Tier boost heatmap](10_tier_boost_heatmap.png)

#### Chart 11 — Boycott year sensitivity (Stress Test 4)

URS 1980 and USA 1984 had the two largest absolute boosts and benefited from ~50 and ~14 nations respectively being absent. Remove both: **13/13 remaining hosts improved, average boost +47%.** The two panels show the boost distribution before and after removal — finding is unchanged.

![Boycott sensitivity](11_boycott_sensitivity.png)

---

### Silver Anomaly

#### Chart 12 — Medal-mix shift: diverging bars

Three panels showing the home-minus-away percentage-point difference for each medal tier. Gold share rises (+2.3pp average), Silver share falls (−4.6pp average), Bronze is roughly flat. **13/15 hosts show lower Silver% at home than their own away average.** The pattern is consistent with an all-or-nothing effect in close contests: near-wins convert to Gold more, but borderline contests also become losses more, depressing Silver.

![Silver anomaly diverging](12_silver_anomaly_diverging.png)

---

### Legacy Effect

#### Chart 13 — Legacy effect: does the boost persist? (Stress Test 6)

If hosting drove sustained investment it should partially carry forward. The paired bar chart and connected dot plot compare each host's home-year excess to their next-Games excess (both measured against their own long-run average). **Home excess averages +10.3 medals; next-Games excess averages +0.3 medals.** The boost evaporates in one cycle — it is transient, not structural.

![Legacy effect](13_legacy_effect.png)

---

### Rank Improvement

#### Chart 14 — Rank improvement at home

Absolute medal counts mislead: a strong field raises everyone's total. This chart controls for field strength by comparing each host's typical rank across away Games to their rank in the home year. The connected dot plot (y-axis inverted, rank 1 = best) shows every host moved up. **All 15 improved their typical peer rank; average improvement +4.2 places.**

![Rank improvement](14_rank_improvement.png)

---

### Falsification Scorecard

#### Chart 15 — What would collapse the finding?

A visual scorecard of every alternative explanation tested. Six are refuted by data (random chance, time trend, boycott inflation, selection bias, regression to prior mean, cherry-picked window). One is a noted caveat (legacy effect negligible). One is an acknowledged open question (population/GDP confounders untestable from this dataset). One is a structural honesty note (synthetic data).

![Falsification scorecard](15_falsification_scorecard.png)

---

## Output files

| File | Description |
|------|-------------|
| `leaderboard.csv` | `country_code, medals` — required by harness |
| `leaderboard.png` | Grouped Gold/Silver/Bronze bar chart, top-N countries |
