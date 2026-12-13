# Phase 1B — Premium UI

## UI technologies

The dashboard uses React 19, Next.js App Router, TypeScript, Tailwind CSS 4, custom CSS, Framer Motion (already installed), and Recharts. This phase added no dependencies.

The site typography is also configured in `dashboard/src/app/globals.css`: its sans-serif stack prefers Avenir Next, Segoe UI, or the operating system's default sans-serif, and its monospace stack prefers Cascadia Code, SFMono-Regular, or Consolas. These are system-font fallbacks, so the browser uses an installed font and the production build does not need to fetch Google Fonts. The exact face can vary slightly between devices.

## Files and structure

Phase 1B updated `dashboard/src/app/page.tsx`, `components/Hero.tsx`, `components/IndiaNightMap.tsx`, `components/Nav.tsx`, `components/cricket/PredictionCards.tsx`, `components/ResultCards.tsx`, `components/cricket/Panels.tsx`, `app/globals.css`, and `lib/site.ts`. These files handle the homepage composition, hero and map, navigation, match/prediction presentation, and shared visual styles. No route data or backend files changed.

The app is composed from shared components: header and format controls, hero, summary strip, match sections, prediction history, analytics, then footer. `dashboard/src/app/page.tsx` composes the homepage; `dashboard/src/components/cricket/FormatPage.tsx` uses shared components for Test, ODI, and T20I routes. The existing `SportTabs` component supplies the format links.

## Concepts to learn

- **React and Next.js:** component composition, props, list rendering, App Router segments, server/client component boundaries, and linking between page sections.
- **TypeScript:** shared data types make the UI consume existing cricket exports without changing their shape.
- **Tailwind and CSS:** responsive breakpoints, custom properties, CSS Grid/Flexbox, pseudo-elements, keyframes, transitions, and `prefers-reduced-motion`.
- **Motion:** the hero uses a short entrance animation; cards and controls use small hover/selection transitions. Reduced-motion preferences disable these effects.
- **Data honesty:** badges and prediction details are rendered from existing export fields; the interface does not create new match or model values.

To understand the implementation, start with `dashboard/src/app/page.tsx`, follow its imports into `components/`, then review `dashboard/src/lib/cricket.ts` for the exported data types and `globals.css` for shared visual behavior.

# Phase 2 — Historical Cricket Data

## Source and files

The first historical data foundation uses Cricsheet's India men's JSON archive. The original ZIP is retained at `data/raw/cricsheet/india_male_json.zip`; the importer reads it in memory without extracting or changing the archive. `data/raw/cricsheet/README.md` records provenance and checksum. The reproducible importer is `scripts/ingest_cricsheet.py`, its normalized schema and validation live in `src/sports/cricket/data.py`, and the match-level output and manifest are under `data/processed/cricket/`.

The archive contains 1,021 supported India men's international matches from 2001 through 2026: 526 ODIs, 276 T20Is and 219 Tests. Domestic T20 and other domestic matches are excluded by requiring Cricsheet's international team type. Cricsheet T20 records become T20I only after that filter. The manifest retains source format counts, JSON data versions, exclusions, archive SHA-256, date range and result/status counts.

## Schema and labels

Each CSV row represents a match and includes match ID, format, date/season/year, venue/city/country when supplied, teams, India and opponent, toss, innings summaries, result, winner, status and source provenance. Innings are a JSON-encoded list with batting team, runs, wickets, legal deliveries, declaration/forfeiture/super-over flags and target fields. Missing source values remain empty; the importer does not invent venue country or home/away status.

Test targets are `INDIA_WIN`, `DRAW` or `OPPONENT_WIN`. ODI and T20I results use India/opponent wins. Limited-overs ties and no-results remain in the history with a null training result and explicit status; a source eliminator or bowl-out winner is retained as a completed win. They must not be silently treated as losses. All rows are marked `HISTORICAL_DATA` and cite Cricsheet. Phase 3 connects this dataset to the historical cricket model pipeline; unrelated dashboard sections remain `DEMO DATA`.

## Rebuild and validation

Run `python scripts/ingest_cricsheet.py` to recreate the processed CSV and manifest from the checked-in raw archive. The importer uses Python standard-library ZIP, JSON, CSV, hashing and date modules. Focused normalization and archive tests live in `tests/test_cricket_data.py`; cricket model tests remain separate. Phase 3 adds `build_historical_features` to map result labels and generate lagged Cricsheet features. The original `build_features` path remains for synthetic demo exports.

## Concepts to learn

- **Data provenance:** raw source archive, immutable input, source URL and checksum make the derived table auditable and repeatable.
- **Schema normalization:** formats, teams, results and innings are converted into a stable match-level representation while missing source fields remain missing.
- **Target definition:** unresolved ties and no-results are not losses; format-specific target classes prevent false labels.
- **Leakage control:** match outcomes and innings totals are labels or post-match data, not pre-match predictors. Any future evaluation should split chronologically and construct features only from earlier matches.
- **Data contracts:** validation rejects duplicate IDs/identities, malformed teams/dates, invalid targets and inconsistent winner/status metadata before export.

# Phase 3 — India Cricket Prediction Engine

## What the engine does

The engine reads the 1,021-match Cricsheet India men's international table. It builds Test, ODI and T20I features separately, fits a calibrated logistic regression for each format, evaluates with expanding chronological holdouts, saves local model artifacts, and exports evaluation results to the dashboard. The dashboard prediction cards are labelled `HISTORICAL BACKTEST`. They are simulated holdout estimates, not calls preserved from before those matches. Upcoming fixtures come from the manually verified registry in `data/cricket/verified_fixtures.json`; it is not a live schedule or score feed. When its records are stale or invalid, the API returns an unavailable state.

Rebuild the source table with `python scripts/ingest_cricsheet.py`, then run `python scripts/train_cricket_models.py` and `python scripts/export_cricket_data.py`. Training saves ignored `.joblib` files under `models/cricket/`, full per-format ledgers under `data/processed/cricket/evaluations/`, and a compact dashboard evaluation export. The analytics exporter reads the normalized CSV and rewrites results, form, head-to-head and stadium aggregates using Cricsheet matches only. Player scorecards remain unavailable because the normalized dataset does not contain reliable player tables. The separately maintained fixture registry holds the schedule. The local FastAPI endpoint is `POST /cricket/predict` with a format and known opponent. It refuses dates inside the model's training range, unknown opponents, or missing artifacts/features. Outputs are labelled `MODEL PREDICTION`; this endpoint does not discover fixtures or live information.

## Concepts: concept, why, project use, next step

1. **Cricsheet and source data.** **Why:** match scores need a traceable source. **Here:** Cricsheet supplies dated men's international scorecards and innings summaries; ties/no-results are preserved. **Next:** learn JSON schemas, missing-data checks, licensing and provenance.
2. **Feature engineering.** **Why:** models need numeric clues that summarize earlier performance. **Here:** `features.py` transforms earlier matches into a pre-match feature row. **Next:** practice pandas transforms and inspect one row by hand.
3. **Elo and opponent strength.** **Why:** beating a strong opponent carries different evidence than beating a weak one. **Here:** each format tracks India and opponent Elo ratings; pre-match ratings/difference are features, updated only after the match. **Next:** derive Elo's expected-score formula and experiment with its K factor.
4. **Recent form.** **Why:** team strength changes over time. **Here:** India win rate uses at most the previous ten resolved matches in that format, never the current result. **Next:** compare windows using only chronological validation.
5. **Head-to-head.** **Why:** some matchup patterns differ by opponent. **Here:** win rate and resolved-match count use earlier India-versus-opponent results. **Next:** test whether head-to-head helps beyond Elo with a future ablation study.
6. **Batting and bowling features.** **Why:** runs, wickets and legal deliveries describe team performance. **Here:** prior innings summaries supply batting average, run rate, wickets lost, bowling economy/average, bowling wickets and (for Tests) first-innings runs. **Next:** study correct aggregation denominators and innings with zero dismissals.
7. **Features omitted on purpose.** **Why:** unavailable or post-match facts can create false certainty or leakage. **Here:** country is empty, so home/away is not inferred; toss is omitted because it is not known before the toss. Batter-level strike rate, boundaries and over-phase aggregates are absent from the normalized table. **Next:** verify/enrich a source before adding these features.
8. **Why separate Test/ODI/T20I?** **Why:** Tests can draw and last days; formats have different scoring patterns. **Here:** Test has India/draw/opponent outcomes; ODI/T20I have India/opponent outcomes, each with its own feature set and model. **Next:** compare separate models to a shared model without mixing validation dates.
9. **Logistic regression and XGBoost.** **Why:** logistic regression is a stable, interpretable baseline for a modest dataset and yields probabilities. **Here:** standardized inputs feed logistic regression, then sigmoid calibration. The optional XGBoost wrapper remains, but this backtest uses logistic regression; no evidence yet shows XGBoost is better here. **Next:** learn regularization and compare XGBoost on identical chronological folds.
10. **Training and probability predictions.** **Why:** the goal is a distribution over outcomes, not just a winner label. **Here:** the model learns from earlier labeled matches; probabilities sum to one. A 0.60 India probability is the model's estimated chance under learned patterns, not a guarantee. **Next:** study class imbalance and compare a simple base-rate baseline.
11. **Walk-forward evaluation.** **Why:** random shuffling can let future matches influence predictions for the past. **Here:** expanding windows train on earlier matches and predict later blocks. Saved records include match ID, class probabilities, predicted/actual class, correctness, model version, training cutoff and evaluation time. **Next:** learn rolling-origin validation and keep preprocessing inside each fold.
12. **Accuracy, precision, recall and F1.** **Why:** a single score hides different errors. **Here:** accuracy is total correct; ODI/T20I precision, recall and F1 treat India win as positive; Test uses macro F1 to weight its three classes equally. **Next:** inspect confusion matrices and identify which outcome is missed.
13. **Log loss and Brier score.** **Why:** overconfident wrong probabilities should be penalized. **Here:** log loss penalizes low probability on the actual class; multiclass Brier averages squared differences from a one-hot result. Lower is better. **Next:** calculate both for a tiny example by hand.
14. **Calibration.** **Why:** predictions near 70% should happen about seven times in ten over comparable cases. **Here:** sigmoid calibration is fitted inside each training fold; confidence-bin summaries are exported. Small bins are noisy. **Next:** learn reliability diagrams and compare calibrated with uncalibrated predictions.
15. **SHAP.** **Why:** users need to know what moved a prediction. **Here:** SHAP's permutation explainer attributes changes in the calibrated predicted-class probability relative to a training background sample, returning positive and negative factors. If SHAP fails, prediction remains available and explanation status says unavailable. **Next:** learn Shapley values, feature dependence and correlated-feature attribution.
16. **Model versioning and artifacts.** **Why:** predictions must identify the fitted model that produced them. **Here:** metadata records format, model type, feature version, Cricsheet date range, training time and walk-forward metrics; local joblib binaries are ignored by Git and rebuilt by the script. **Next:** learn artifact checksums and the existing MLflow registry.
17. **Prediction flow through the application.** **Why:** model, data and UI contracts must agree. **Here:** Cricsheet CSV → lagged feature builder → format model → calibrated probabilities → optional SHAP → `POST /cricket/predict`; dashboard pages separately read stored backtest metrics and history. **Next:** add a verified fixture source and check feature availability before automating future predictions.

## Actual evaluation from this source snapshot

The scores below are computed by the chronological backtest export, not hand-entered. Folds use a 60-match minimum training window and 20-match prediction steps. Evaluation counts exclude the initial training period and unresolved limited-overs matches.

| Format | Holdout predictions | Accuracy | Precision | Recall | F1 / Macro F1 | Log loss | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Test | 159 | 0.440 | — | — | Macro F1 0.305 | 1.216 | 0.642 |
| ODI | 437 | 0.634 | 0.649 | 0.932 | F1 0.765 | 0.663 | 0.470 |
| T20I | 209 | 0.722 | 0.736 | 0.967 | F1 0.836 | 0.616 | 0.424 |

These are first-baseline measurements, not a promise about future accuracy. India-only matches limit opponent form, classes are imbalanced, and there is no external baseline or uncertainty interval yet. Test log loss and macro F1 show that the three-way Test problem remains difficult.

## Phase 3 dashboard data, frontend requests and labels

### 1. How real historical data becomes analytics

The checked-in Cricsheet archive contains international matches. The ingestion script filters that source to India's men's international matches, normalizes match dates, format, teams, outcomes, venues and innings summaries, and writes `data/processed/cricket/india_internationals.csv`. The dashboard exporter reads only that normalized file. It groups resolved outcomes by format and opponent, calculates a rolling form series from past results, and calculates win rates at stadiums that have enough resolved matches. Unresolved ties and no-results stay out of win/loss totals; Test draws remain draws. The filter excludes domestic competitions, including IPL, before analytics are built.

The CSV is match-level rather than player-level, so it cannot support honest player scorecards. Venue names are not enough to decide whether a match was at home, away or neutral, so the dashboard does not infer those categories. It also does not add fixtures to the schedule when no official source is available.

### 2. How the frontend calls a prediction API

The dashboard renders its existing upcoming-match cards from the server-side fixture registry. A card is eligible for inference only when the fixture has a future date, a fresh verification timestamp and `fixture_source: VERIFIED_FIXTURE_REGISTRY`. The browser sends only the format and match ID to the dashboard's same-origin `/api/cricket/predict` route. That server route looks the ID up in the validated registry response; it does not trust an opponent or probability posted by the browser. It then asks FastAPI to run the existing format-specific model.

FastAPI must have the appropriate trained format artifact and enough prior history. The route checks that returned probabilities are finite, in range, add to one, and include the draw class for Test. Only then does the card display probabilities and the `MODEL PREDICTION` label. No backend credentials are bundled into browser code. The checked-in registry currently contains seven BCCI-listed India–New Zealand fixtures, subject to its seven-day verification window. `CRICKET_API_URL` connects the dashboard to FastAPI; it does not create fixtures.

To use a locally running API, train artifacts, start `uvicorn src.serving.app:app --host 127.0.0.1 --port 8000`, and put `CRICKET_API_URL=http://127.0.0.1:8000` in the dashboard's ignored `.env.local`. A manually verified future fixture must be entered in the registry before inference can run.

### 3. How to read data labels

- **HISTORICAL DATA** means a completed result or aggregate computed from Cricsheet. It describes past matches; it is not a forecast.
- **HISTORICAL BACKTEST** means a model predicted held-out past matches during chronological evaluation. The source has dates but no archived prediction timestamp, so those records are not proof of calls made before kickoff.
- **MODEL PREDICTION** means the trained model returned probabilities for an eligible fixture at request time. It is still an estimate, not a result.
- **DEMO DATA** means illustrative placeholders. Do not treat them as official schedules, results, or measured player performance.
- **UNAVAILABLE** means the current source does not support that section or a usable service/artifact is not configured. Empty or unavailable values are preferable to invented numbers.

### 4. Why a model cannot create an upcoming schedule

A prediction model answers a question about a match after it receives inputs such as format, opponent and date. It does not know that a match has actually been arranged. Inventing an opponent/date would turn an ordinary hypothetical into a false fixture claim. A schedule must come from an official or otherwise verified fixture source; only then can the application decide whether the trained model has enough prior history and a compatible artifact to estimate its outcome.

## What's real and what remains

- **Genuinely historical:** format results, recent results, rolling form, resolved head-to-head and recorded-stadium aggregates exported from Cricsheet; IPL/domestic T20 is excluded.
- **Genuinely ML-driven:** format-specific logistic models fitted from Cricsheet, sigmoid-calibrated probabilities, chronological holdout predictions, computed metrics, and SHAP factors when available.
- **Historical only:** evaluation and prediction-history cards. The source has match dates but no archived prediction timestamps, so these are not verified pre-match proof.
- **Unavailable:** player-level scorecards and prediction trends. Fixture availability depends on the manual registry passing its freshness and schema checks; stale entries are excluded, and older demo schedule rows are not shown.
- **Not live:** no live fixture, toss, score, roster or result integration. The local inference endpoint needs trained artifacts.
- **Data limitations:** venue country is empty; home advantage cannot be assigned safely. The India-only archive lacks each opponent's broader results. Batter strike rate, boundaries and over-phase stats are absent from normalized summaries. Match dates cannot order kickoff times within the same day, so same-day rows share pre-day feature state.
- **Recommended Phase 4:** add a documented and permitted fixture/results source with opponent-wide history and venue-country validation; record genuine timestamped pre-match calls; then add home/away and opponent-form features, compare against baselines, and monitor calibration before automating predictions.

## Phase 4: verified fixtures and prediction history

### Provider investigation and current decision

The fixture API is a separate source from the Cricsheet training archive. I reviewed the providers named in the project brief: [Big Balls Cricket API](https://bigballsdata.com/cricket-api), its [OpenAPI contract](https://bigballsdata.com/openapi.json), and [Cricket Data API pricing](https://cricketdata.org/pricing/), [fixture window documentation](https://cricketdata.org/cricket-score-cricscore-ecricscore-api/) and [CricAPI's documented match detail fields](https://cricketdata.org/how-to-use-fantasy-cricket-api.aspx).

Both services require account registration and a secret API key. The current Big Balls pricing and rate-limit pages document 100 requests/minute and 250 requests/day on Free (500/day with GitHub connected); successful and client-error responses expose quota headers, and 429 responses include `Retry-After`. The current Cricket Data pricing page documents 100 API hits/day on Lifetime Free and says hit tracking is included in responses. These are documented plan limits, not this project's observed account quotas: no provider is selected or authenticated, so no authenticated request or quota response has been observed. However, Big Balls' published match-list contract has a stable ID, participant names, UTC kickoff and status but does not include a match format field on the match object. Its coverage pages describe Test, ODI and T20I categories, but the individual fixture row schema does not establish which category a given future row belongs to. Guessing from the tour name can put an ODI into the Test model.

CricAPI's free plan documents 100 hits/day and upcoming matches around one or two weeks ahead (its simplified score feed specifically covers the next seven days). The documented detail shape includes match type, status, teams, venue and a GMT datetime, but this appears in Fantasy scorecard documentation; the pricing page labels Fantasy API as Trial Mode on the free tier and paid access beyond that. Its generic fixture-list page displays formats, but its linked API reference doesn't expose enough response-schema detail to confirm those same fields on the free list endpoint. Both providers have documentation gaps for this use case. No key was configured here, and no live request was made. That means neither the provider's operational status nor actual India coverage was tested. The project therefore implements a provider-neutral contract and returns `UNAVAILABLE` until a provider can prove format metadata on the free match list and its terms fit the intended deployment. No substitute fixtures are generated.

The remaining integration details also matter before choosing a provider. Big Balls documents `limit`/`offset` pagination, an `x-api-key` or Bearer authorization header, a common response envelope and 429 rate-limit headers including `Retry-After`; its free plan should be rechecked when an account is configured. Its cricket match endpoint exposes UTC kickoff/status but its cricket match-list contract documents no display venue field, so venue might also require a detail call. Cricket Data examples put the key in the `apikey` query parameter and use an `offset` for generic matches; its score fixture feed reports recent and next-week matches. The terms limit materials to personal, non-commercial use without prior consent and prohibit removing source/credit identifiers. Its API is described as manually maintained and a few minutes behind. That account/license caveat is material for a public student project, so check whether the deployment is strictly personal/non-commercial or request permission. Neither provider's error behavior, pagination, cache terms or source freshness have been verified with a live key in this repository.

### Provider adapter, validation and the dashboard path

`src/sports/cricket/fixtures.py` defines the small provider interface and an explicit unavailable implementation. Its normalizer requires a stable ID, cricket sport, men's international classification, one of Test/ODI/T20I, exactly two team names including senior India, a supported status, and a timezone-aware future start. It normalizes instants to UTC, rejects duplicate IDs, and excludes live/completed/postponed/cancelled rows from the upcoming list. A future provider adapter must map its documented response into this strict internal contract before the UI or model can use it.

FastAPI's `GET /cricket/fixtures` exposes that status without including credentials. The Next.js server helper `dashboard/src/lib/server-fixtures.ts` calls it with a timeout and no browser-visible key; the homepage and format pages receive only validated fixtures. The existing prediction proxy looks up the submitted ID in that server-fetched fixture set and checks its future scheduled time before calling FastAPI's verified-fixture prediction endpoint. The browser cannot choose an opponent or schedule. No third-party provider is configured: the checked-in manual registry is the fixture source. `CRICKET_API_URL` is server-side configuration; do not rename it to a `NEXT_PUBLIC_` variable or send provider keys from React.

The schedule is cached server-side for at least one hour in the Next data cache and in the FastAPI process. This keeps page refreshes from repeatedly polling a configured upstream; adapters can ask the cache to wait longer using a returned retry interval such as `Retry-After`. One hourly refresh is at most 24 scheduled calls per day, below the documented 100/day and 250/day free plans, leaving room for other API calls. A multi-worker deployment must also use shared cache storage or coordinate polling across workers; the in-process cache alone is per worker. No provider quota response can be displayed or checked until a provider/key is actually configured. Prediction history remains separately loaded and is never populated from the historical backtest ledger.

### Prediction events and actual results are different data

The existing Supabase/Postgres convention is optional and server-only. `supabase/schema.sql` defines `cricket_prediction_events` with a unique event key. Each saved event records the fixture, teams, format, scheduled kickoff, model prediction time/version, predicted class, probabilities and source. A Test event must retain India/draw/opponent probabilities; an ODI or T20I event accepts India/opponent only. The key is a SHA-256 hash of the fixture ID, model version and prediction's UTC calendar date. That gives the application one immutable snapshot per fixture/model/day: repeated page loads that day are duplicates, while a prediction generated on a later day gets a new row and preserves earlier history.

The full persistence path is `PredictionCards.tsx` → the Next.js `/api/cricket/predict` proxy → FastAPI `POST /cricket/fixtures/{fixture_id}/predict` → the format-specific `CricketPredictionService` → `insert_cricket_prediction_event` in `src/ingestion/supabase_store.py`. FastAPI writes only after it validates the fixture, model output classes, and probability values. The storage function reports `stored`, `duplicate`, or `unavailable`; database failures are logged with the exception type only, so error text cannot accidentally expose request data or credentials. The prediction response still gives the model result if storage is unavailable, but `history_status` says it was not saved. A duplicate is identified as `already_recorded`, not mislabeled as a storage outage.

`GET /cricket/predictions/history` calls `fetch_cricket_prediction_events`, which orders rows by `predicted_at` descending and applies a bounded result limit. This is how the dashboard can show the newest saved snapshots first. It does not query the historical backtest ledger, and a predicted class is never treated as an actual match result.

**Interview explanation:** “I use a deterministic idempotency key so retries do not create duplicate rows. The key includes the UTC date, which keeps repeat requests within a day idempotent but allows a later daily prediction snapshot to be appended. The database's unique constraint is the final concurrency-safe duplicate guard. I distinguish a unique-key conflict from other database errors, and the read endpoint sorts by prediction time so recent events appear first.”

`actual_outcome` and `result_verified_at` are separate nullable fields. The storage helper `attach_verified_cricket_result` rejects results unless a provider status is `finished`; it never copies a prediction into the actual-result field. `GET /cricket/predictions/history` returns saved events, and the dashboard's Stored Prediction History panel renders actual result as “Not verified yet” until that field is filled. Historical walk-forward evaluation remains under a distinct Historical Backtest Ledger heading, because those rows are not timestamped calls made before a real scheduled match.

Supabase remains optional for existing project functions, but these persisted events require the new table migration. Run the contents of `supabase/schema.sql` in the project's Supabase SQL Editor after configuring `SUPABASE_URL` and a server-only `SUPABASE_KEY`. If storage is not configured, the API reports unavailable and does not claim the event was persisted. A completed-match result poller is intentionally not active while the selected fixture provider is unresolved; the result helper is guarded, but it is not yet fed by an external result source.

### Tests and setup

`tests/test_cricket_fixtures.py` tests the internal normalized schema with local records for each format, invalid metadata, duplicates and filtering completed fixtures. `tests/test_cricket_prediction_history.py` mocks Supabase operations to test append/duplicate behavior, Test draw versus limited-overs classes, and the separate verified-result update. `tests/test_serving.py` continues to cover the trained prediction API. These tests do not contact a provider and consume no quota. Until a permitted provider adapter is completed, timeout/authentication/rate-limit behavior at a provider boundary has no live implementation to test; the dashboard and upstream request wrappers return unavailable on timeout or service errors.

Local setup from the repository root:

```powershell
.venv\Scripts\Activate.ps1
python -m pytest tests/test_cricket_fixtures.py tests/test_cricket_prediction_history.py tests/test_serving.py -q
Set-Location dashboard
npm run lint
npm run build -- --webpack
```

For a local dashboard-to-FastAPI connection, put `CRICKET_API_URL=http://127.0.0.1:8000` in `dashboard/.env.local`, start the API with `uvicorn src.serving.app:app --host 127.0.0.1 --port 8000`, and start the dashboard with `npm run dev` from `dashboard`. The FastAPI service reads the manual registry by default; no third-party fixture key is needed. A registry record must still pass its verification freshness window and all required schema checks.

## Phase 4 alternative: manual verified fixture registry

The third-party fixture integrations are deferred. The project reads the version-controlled `data/cricket/verified_fixtures.json` file through `src/sports/cricket/fixtures.py`; it does not call a fixture vendor. Fixtures are rechecked against official BCCI schedules and match-centre pages, such as the [2026–27 home-season announcement](https://www.bcci.tv/news/article/fixtures-unveiled-for-team-india-s-international-home-season-2026-27). The active registry keeps only fixtures that are still upcoming and recently verified. Its IDs are stable registry-local identifiers; they are not BCCI or provider match IDs. Do not add sample or guessed matches as if they were real. Remove entries when they become past, stale or no longer verifiable.

The registry is JSON with a schema version, a configurable freshness window in days, and fixture records. Schema-only example (the values below are placeholders, not a match):

```json
{
  "schema_version": 1,
  "verification_max_age_days": 7,
  "fixtures": [
    {
      "id": "<stable registry-local ID; not a provider match ID>",
      "teams": ["India", "<verified senior international opponent>"],
      "format": "<TEST | ODI | T20I>",
      "scheduled_start": "<ISO-8601 timestamp with timezone>",
      "source_url": "<authoritative fixture source URL>",
      "verified_at": "<ISO-8601 verification timestamp with timezone>",
      "verification_status": "verified",
      "gender": "men",
      "competition_type": "international",
      "team_level": "senior",
      "status": "scheduled",
      "venue": "<optional verified venue>"
    }
  ]
}
```

To add a match, check an authoritative schedule page, confirm it is an India men's senior international and that its exact format, participants, start time and timezone are explicit, then use a stable internal ID and record the source URL and current UTC verification time. Add the record with all required explicit classification fields. Do not infer gender, level or format from a tour title. Update changed fixtures from a fresh source check; remove cancelled, completed, past, stale, or no-longer-verifiable records. The default freshness window is seven days and can be changed in the registry file. The API rejects entries missing required metadata, with duplicate IDs, invalid timestamps, past kickoff, unknown format/status, or verification older than that window. Invalid entries are excluded and logged by array position without printing their full contents.

### Reverification and freshness check (2026-11-02)

Before refreshing the timestamps, I reopened the official schedule and checked the latest BCCI tour updates. The schedule still lists five ODIs at Auckland (Nov 4), Wellington (Nov 7), Hamilton (Nov 10), and Mount Maunganui (Nov 13 and 15), all at 7:30 AM IST. It lists Tests at Wellington (Nov 19) and Christchurch (Nov 27), both at 3:30 AM IST. The [October 30 India and India A squad update](https://www.bcci.tv/news/article/india-and-india-a-squads-updates-for-new-zealand-tour) confirms the first ODI date and Test series start; it changes player availability/squad composition, not the match schedule. The [October 31 update adding Auqib Nabi](https://www.bcci.tv/news/article/squad-update-auqib-nabi-added-to-squad-for-first-three-odis-against-new-zealand) is also a squad change and does not alter fixture details. The full schedule remains the source for the exact venues and dates.

After that check, all seven existing records retained their stable internal IDs, teams, formats, IST kickoff timestamps, venues, and original schedule source URL. Only `verified_at` was refreshed to `2026-11-01T20:31:55Z`, the UTC verification time. This timestamp is evidence of the recheck performed then; changing it without reopening the official source would not be a valid way to renew a fixture.

The normalizer in `src/sports/cricket/fixtures.py:normalize_fixture` requires a timezone on both `scheduled_start` and `verified_at`. It converts them to UTC, rejects a start time that is not in the future, rejects a verification timestamp in the future, and rejects verification older than the registry's `verification_max_age_days`. `VerifiedFixtureRegistry.upcoming` applies that rule to each record, excludes invalid or duplicate IDs, sorts the remaining fixtures by start time, and returns `unavailable` if none remain. FastAPI's `GET /cricket/fixtures` returns that feed; it does not bypass validation. Thus freshness is checked at request time, not just when JSON is edited.

### Current fixture review (2026-12-13)

I rechecked the upcoming senior men's international schedule against the [official BCCI home-season announcement](https://www.bcci.tv/news/article/fixtures-unveiled-for-team-india-s-international-home-season-2026-27), the [Sri Lanka series page](https://www.bcci.tv/series/international/65d2b784-4a75-41ca-8415-a345042030d6/sri-lanka-in-india-9061), the [Zimbabwe series page](https://www.bcci.tv/series/international/c348c2a2-885d-4261-ba60-0af0c6ebf4ec/zimbabwe-in-india-9062), and the [Australia series page](https://www.bcci.tv/series/international/8ffad180-4e39-4c12-a7a5-dd972d16900d/australia-in-india-9063). Those pages confirm the remaining Sri Lanka ODIs and T20Is, the Zimbabwe ODIs and the Australia Tests, including teams, format, match dates, start times and venues. Verification was recorded at `2026-12-13T14:34:22Z`. The New Zealand Test on Nov 27 and Sri Lanka ODI on Dec 13 had already started or passed, so they were removed from the active upcoming registry. The 13 still-future records keep their existing stable IDs. Prediction history and actual-result records are separate and were not changed.

In simple terms, `verified_at` is the time a person last checked an authoritative schedule. The API compares it with the current time and the seven-day limit every time the registry is refreshed. It also checks that kickoff is still in the future. If either check fails, that record cannot appear as upcoming. A maintainer must reopen the official source before recording a new verification time; editing the timestamp alone does not verify a match.

`CRICKET_FIXTURE_REGISTRY_PATH` can point the Python service at an alternate registry file for local use; otherwise the repository registry is used. `GET /cricket/fixtures` returns only normalized eligible records with the `VERIFIED FIXTURE` label, source URL and verification time. The dashboard's server-side proxy checks the marker, required metadata and future timestamp; no credential or external fixture call is involved. Its existing cache plus the FastAPI process cache prevent a registry reread on every browser request.

For an eligible fixture, the existing FastAPI prediction route invokes the trained model for that format. It returns unavailable when the artifact is missing or probabilities fail validation. A deterministic event key based on fixture ID, model version, and UTC prediction date prevents repeated page loads on the same day from creating duplicate history entries while allowing newer daily snapshots. The recorded prediction time and model version remain prediction metadata. Historical Cricsheet match data and walk-forward backtest rows remain separate, while `actual_outcome` is only populated by the separate verified-result path after a completed result is independently confirmed. A prediction is never a result.

### Displaying match times in IST

UTC (Coordinated Universal Time) is the shared reference clock used for timestamps across servers and databases. IST (Indian Standard Time) is UTC+5:30. The fixture registry and Supabase keep the original timezone-aware timestamps in UTC, so sorting, duplicate checks and API communication use one unambiguous instant. The dashboard converts those same ISO timestamps only when it displays them.

`dashboard/src/lib/datetime.ts` uses JavaScript's `Intl.DateTimeFormat` with the explicit `Asia/Kolkata` timezone. The browser does not add five hours and thirty minutes by hand; `Intl` converts the instant, including the Indian calendar date when a UTC time crosses midnight. The helper requires a timezone in the input, uses a stable English date style and shows `Time unavailable` for missing or invalid timestamps. Upcoming prediction cards, stored prediction history and available prediction timestamps in analytics panels use this shared formatter.

**Interview explanation:** “We persist UTC so every service refers to the same instant regardless of its machine timezone. At the UI boundary, `Intl.DateTimeFormat` renders that instant in `Asia/Kolkata`. This keeps storage and model inputs unchanged while giving Indian users a readable local time, and it correctly handles dates that roll over at midnight.” Date-only historical match records remain date-only because they do not contain a time instant to convert.

This manual registry does not discover schedule changes, fetch results, or make data live. A maintainer must revisit the source at least within the configured freshness window. If the checked-in entries expire or are not updated, validation drops them and the dashboard returns to its unavailable state. The registry is not a guarantee that model artifacts or opponent history can support a prediction.
