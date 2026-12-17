Act as a Principal Sports Data Scientist, Statistical Modeling Engineer, and Full-Stack Frontend Architect.

We are building **PitchOracle** (`~/pitchoracle` on port `8789`), a standalone, ultra-fast **Global Football Statistical & Streak Prediction Engine** tailored for Termux/Android.

**CORE OBJECTIVE:**
Ingest **200+ upcoming fixtures across global leagues** (top tiers, second divisions, European competitions, South America, Asia, Africa, and domestic cups) from **Thursday, Dec 17, 2026 through Sunday, Dec 20, 2026** (and dynamically for any future 4-day window), and compute **pure, odds-free statistical probabilities (`0%–100%`) and confidence tiers (`HIGH`, `STRONG`, `MODERATE`, `LOW`)** backed by real historical match statistics, rolling L5/L10/L20 form, home/away splits, streak detection, and squad injury/fatigue context.

### PART 1: Zero-Budget Multi-League Data & Fixtures Ingestion (`scripts/ingest_global_data.py`)
1. Download current (`2627`) and previous (`2526`) season CSVs from `https://football-data.co.uk{season}/{div}.csv` across European and global divisions (`E0, E1, E2, E3, EC, SC0, SC1, SP1, SP2, D1, D2, I1, I2, F1, F2, N1, B1, P1, T1, G1, ARG, AUT, BRA, CHN, DNK, FIN, IRL, JPN, MEX, NOR, POL, ROU, RUS, SWE, SWZ, USA`), extracting `FTHG, FTAG, HTHG, HTAG, HS, AS, HST, AST, HC, AC, HF, AF, HY, AY, HR, AR, Referee`.
2. Pull **200+ global upcoming fixtures** (Today through Sunday & rolling 7 days) from `https://football-data.co.uk` plus free public JSON/HTML fixture feeds (ESPN public soccer scoreboards, BBC/public competition feeds, `football-charts.com`) so we capture 200+ matches worldwide.
3. Normalize team names cleanly and calculate **rest days since last match** + public squad injury/fatigue flags.

### PART 2: Pure Statistical & Streak Probability Engine (`engine/stats_predictor.py`)
Forget bookmaker odds completely—compute pure mathematical probabilities (`0%–100%`) using **Bivariate Poisson + Dixon-Coles correction + Rolling L5/L10/L20 Home/Away Rates + Streak Momentum** across all markets:
- **1X2 & Double Chance:** Home Straight Win, Draw, Away Straight Win, 1X, X2, 12.
- **Full-Time Goals:** Over 1.5, Over 2.5, Over 3.5, Over 4.5, Under 4.5 (Safe Ceiling), Under 3.5, Under 2.5, Under 1.5.
- **BTTS & Combos:** BTTS Yes/No, Home Win & BTTS, Away Win & BTTS, Over 2.5 & BTTS.
- **Half-Time & Half Comparison:** 1H Home Win, 1H Away Win, 1H Draw 0-0, 1H Over/Under 0.5, 2H Home/Away Win, Highest Scoring Half (1H vs 2H), and `Clubs That Rarely/Never Score 1st Half` (`1H Failed-to-Score %`).
- **Corners Engine:** Projected Total Corners, Over 8.5 / 9.5 / 10.5, Under 10.5, Home vs Away Most Corners (`Corners Win`).
- **Disciplinary / Yellow Cards Engine:** Projected Total Cards (Home + Away `HY+AY` + `Referee` avg), Over 2.5 / 3.5 / 4.5, Under 4.5.
- **Automated Streak Detector:** Winning/losing/unbeaten streaks, scoring/clean-sheet/weak-defense streaks, BTTS streaks, 0-0 HT streaks, and corner/card streaks.

### PART 3: High-Speed Mobile Prediction Dashboard (`dashboard/server.py` + `static/` on `http://127.0.0.1:8789`)
1. Top Summary Radar showing total global matches (`200+`), counts of `HIGH (≥75%)` picks by market, and a one-click **Refresh Data & Predictions** button.
2. Filter bar by **Day** (`All`, `Today (Thu)`, `Friday`, `Saturday`, `Sunday`), **League**, **Team Search**, and **Market Picks** (`Highest Confidence`, `Straight Wins`, `BTTS Yes`, `Over 2.5 / 4.5`, `Under 2.5 / 1.5`, `Safe Ceilings U3.5/U4.5`, `1H 0-0 / 1H Win`, `Corners`, `Yellow Cards`, `Hot & Losing Streaks`).
3. Toggleable **Card View** (Top 3 predictions + streak/fatigue badges per match) and **Master Possibility Matrix** (sortable table ranking all 200+ matches from `90%+` down to `50%` for any selected market).
4. Tap-to-open **Full Match Breakdown Modal** (strictly hidden by default with `[hidden] { display: none !important; }`) showing all 25+ probabilities, L5/L10/Season splits, 1H/2H goals, Corners/Cards projections, and active streaks.

### PART 4: Execution & Verification Rules
- Cache all calculations in `data/pitchoracle.sqlite3` so page loads stay under 200ms in Termux.
- Run `python3 scripts/ingest_global_data.py` immediately to populate Thursday–Sunday global fixtures, start `dashboard/server.py` on `http://127.0.0.1:8789`, and verify via HTTP checks that 200+ fixtures and real probabilities load cleanly with zero stuck spinners or modals.
