## The Repair

The tool ran and printed cleanly but was wrong in layers. Most numerically damaging: one row per athlete per event, so a 12-player basketball team winning gold appeared as 12 golds — inflating every country ~3x (19,326 rows → 6,358 real event-medals). Fix: deduplicate on `(year, event, country_code, medal)`. Second critical bug: a bare `except: pass` around a dict lookup silently dropped 579 rows whose labels didn't match Gold/Silver/Bronze exactly — variants like `'1st'`, `'GOLD '`, `'G'`, `'bronze'` — gone without a trace. Fix: a `normalize_medal()` mapper before any logic runs. Additional fixes: 40 null country_codes and 167 full duplicates counted silently; chart Y-axis at min−20; leaderboard sorted by total not gold-first; country names absent; hardcoded API token and `os.system()` shell-injection removed. Post-clean assertions now verify medal distribution and boycott-year zeros.

One dedup path worth naming and rejecting: split team/individual events, use athlete name for individual sports. Broken here — all 360 athlete names repeat across every country (synthetic data), so name-based dedup merges athletes from different nations. Verified: athlete dedup produces 18,544 rows vs. the correct 6,358. Event-level is the only defensible approach.

## Data Decisions

Three quirks required judgment. First, medal label noise must normalize before dedup — corrupted keys corrupt downstream counts. Second, every sport has one generic event name ("Athletics event" covers 100m, marathon, shot put) and athlete names are non-unique across countries. The only defensible key is `(year, event, country_code, medal)`. Third, political discontinuities (URS/RUS, GDR/FRG/GER, TCH/CZE/SVK) are flagged as caveats, not merged — that decision requires domain judgment the data cannot supply.

## The Finding

**Every host nation outperformed its own historical per-Games average when hosting — 15/15, average +47%.** Range: Japan 1964 (+16%) to Brazil 2016 (+83%). The naive answer is "USA dominates." The honest question is whether a country's count at a specific Games reflects programme strength or situation — home hosting is the clearest situational signal here.

The honest version is narrower: Mexico 1968 and Greece 2004 improved vs their own baseline yet finished below the year's median. All 15 hosts improved their typical rank (+4.2 places average), but 2 of 15 did not beat the field. Defensible claim: hosting lifts a country relative to itself; it does not guarantee hosts win.

Stress tests: removing boycott years (1980, 1984) gives 13/13 at +47.0%. Holds gold-only — not a bronze-accumulation artifact. Trend-control shows host years exceed each country's projected trajectory by +10.2 medals, ruling out general upward drift. The boost collapses the following Games (+0.3 excess vs +10.3 at home) — one-cycle phenomenon, not a legacy. Ceiling: 15 data points, no population control, synthetic dataset. Consistent pattern — not a causal proof.
