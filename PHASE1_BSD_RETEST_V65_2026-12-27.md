# BSD five-league re-test — V65
Research / engineering date: 2026-12-27 (Europe/Istanbul, UTC+3)
Status: **EXPERIMENTAL / QUARANTINED — live authenticated retest pending**

## What changed

The repository already contained `bsd_collector.py` and `test_bsd_collector.py`; the previous probe was not a clean source rejection. Its five-league mapping was pinned to a 2026-12-14 ID table. The old mapping assigned BSD league ID `15` to Germany, but the current BSD public league page for `/leagues/15/` identifies it as Switzerland's Super League. This proves that the static crosswalk was stale/wrong and could explain the prior missing season IDs and near-empty returns.

The collector now resolves each league at run time using `GET /api/v2/leagues/?country=<country>` and exact canonical-name matching. It fails closed if a league is missing or ambiguous, then requests `GET /api/v2/leagues/{id}/season/` and uses that current season ID for fixtures. No fuzzy matching or hardcoded league IDs remain.

## Collector and workflow changes

- Added dynamic country-scoped league resolution for England, Spain, Germany, Italy and France.
- Kept each BSD response in a provider-specific raw directory on the ephemeral GitHub runner only; each payload is SHA-256 hashed and has an observed UTC retrieval timestamp.
- Added explicit counts for known vs non-empty unavailable-player data; `null` is not treated as an empty injury list.
- Updated lineup handling to use BSD's documented `lineup_status` (`confirmed`, `predicted`, `unavailable`) and to count confirmed status only when a lineups payload is present. Predicted XI never counts as confirmed.
- Added estimated-xG match flag count and retained per-shot non-null xG field counts.
- Added `.github/workflows/bsd-private-five-league-probe.yml`, manually triggered with a bounded sample of up to five matches per league. It requires the private `BSD_API_KEY` Actions secret, retains only a sanitized summary artifact for 14 days, and deletes raw runner-local payloads at job end.
- Added `test_bsd_collector.py` to the PR regression suite and `bsd_collector.py` to the Python compilation step.
- Updated `source_rights_registry.csv`: BSD remains quarantined pending a new authenticated run and upstream-rights clarification.

## What still needs live verification

1. Exact league IDs and 2026/27 season IDs returned by the provider for all five countries.
2. Current and upcoming fixture counts, including correct pagination/coverage behaviour.
3. Shotmap depth: count shots per match, null xG, xG estimated flags, and compare shot-level sums to BSD match-level xG without assuming all shots carry xG.
4. Confirmed XI coverage and timing; `predicted` must remain separate. A captured confirmed lineup is eligible only if our own `observed_at_utc` is earlier than the actual kickoff.
5. `unavailable_players`: distinguish `null` (unknown/unavailable) from a known empty list and a populated list.
6. Odds: identify free consensus-only response, market and quote timestamp semantics; do not describe consensus prices as bookmaker-specific.
7. Compare fixtures/results against official sources; retain raw response hashes privately and report sanitized per-league QA only.

## Rights and model-use gate

BSD API Data License v4.0 (effective 2026-10-01) permits internal storage, historical snapshots, research, backtesting, model development/evaluation and AI/ML training. It prohibits resale, sublicensing, mirroring or redistribution of raw data as a standalone dataset/feed. The same licence says BSD compiles from public sources, third-party providers and its own calculations; it does not warrant that data is free of third-party rights, and places third-party IP/database and gambling-law compliance on the user. It also disclaims suitability for wagering or financial decisions.

Decision: the provider's own licence is promising for internal model R&D, but it does not establish the upstream rights chain. Do not promote BSD to production features or count it toward Phase 1's 100 eligible prospective locks until upstream provenance/use is clarified and all technical checks pass.

## Execution

The new workflow is in the V65 PR branch. It cannot make an authenticated request without `BSD_API_KEY`; the key must be stored only in GitHub Settings → Secrets and variables → Actions. Never paste the key into chat or commit it. Run the workflow after the branch is available for manual dispatch; suggested first run is a short upcoming window with `status=upcoming`, then a bounded finished window for shotmap depth.

## Preservation

No changes to `main`, the 529-match archive, existing source payloads, existing forecast locks, model coefficients, PR #62, or any other provider namespace. BSD remains isolated from PitchAPI, XGMind, 11footy, OpenPlay and xGTables.
## First authenticated probe — 2026-12-27 (Europe/Istanbul)

GitHub Actions run #1 completed at approximately 03:04 Istanbul. The private API secret was available and the collector made 10 authenticated requests (five country-scoped league indexes plus five current-season endpoints). The exact league resolver succeeded for all five target competitions and returned provider IDs: Premier League 1, La Liga 3, Bundesliga 5, Serie A 4, Ligue 1 6.

However, all five current-season endpoint responses yielded no season ID under the original response parser. Consequently, no event list, match detail, shotmap, lineup, injury or odds endpoints were queried; the probe returned zero events and zero shots. This is a season-response parsing/availability blocker, not evidence that BSD has no match data. The old hardcoded crosswalk was demonstrably unsafe: BSD's public page for league ID 15 is Switzerland Super League, whereas the old collector assigned ID 15 to Germany.

The collector now recursively checks documented season response wrappers (`current_season`, `season`, `data`, `result`, `seasons`, `results`) and records only a sanitized structural description of an unresolved season payload. A second authenticated diagnostic run was triggered to identify the actual response shape. It is still in progress at the time of this report update; no second-run result is claimed.

CI validation: GitHub Actions Python regression run #2098 passed in full. The later run #2099 also passed after the private BSD workflow was added. The current season-parser regression additions are being validated in run #2100.

## Current decision

BSD is now a connected, isolated experimental provider, but not yet a usable data source for the model. Do not infer current-season coverage or promote any records until season IDs are resolved and a subsequent probe obtains fixtures and verifies shotmap completeness. Phase 1 remains HOLD.
## Second authenticated probe — 2026-12-27 (Europe/Istanbul)

Run #2 completed successfully at 03:08:04 Istanbul (UTC 00:08:04). All five leagues and current-season IDs resolved:

| League | BSD league ID | Season ID | Upcoming events returned in 14-day window |
|---|---:|---:|---:|
| Premier League | 1 | 1058 | 33 |
| La Liga | 3 | 1307 | 19 |
| Bundesliga | 5 | 1091 | 9 |
| Serie A | 4 | 1375 | 28 |
| Ligue 1 | 6 | 1311 | 9 |

The bounded collector examined 25 upcoming matches (five per league) and successfully fetched 25 event details and 25 stats payloads. Consensus odds were present for all 25. Lineup states: 13 predicted, 12 missing/partial, 0 confirmed. Injury/unavailable-player data was not known in any of these 25 detail payloads (the field was absent/null). Shotmaps were empty for all 25 upcoming fixtures, which is expected for pre-match events and does not establish a historical shot-xG gap. No HTTP 429s or collector errors occurred. 115 provider responses were stored only on the ephemeral runner and deleted after the run; the retained artifact contains only the sanitized summary.

Important: the free endpoint returned consensus odds only, not bookmaker-specific prices. This confirms a useful pre-match market anchor, but not opening/closing bookmaker odds or a complete odds-movement history.

## Next required probe

A separate `finished`-status sample is now configured for a bounded 120-day historical window, up to three matches per league (15 total). This is required to test post-match shotmaps, per-shot xG field names and non-null rates, match-level xG vs shot-level xG reconciliation, and whether unavailable-player / confirmed-lineup fields are populated on completed events. Upcoming-match results are not used as a proxy for historical shotmap coverage.

## Code changes after run #2

- Added explicit extraction of match-level home/away xG and shot-level xG sums without converting missing values to zero.
- Added aggregate reconciliation counters (`matches_with_match_level_xg`, `matches_with_shotmap_xg`, `xg_reconciliation_matches`, `xg_reconciliation_within_0_05`, absolute difference sum).
- Added unit tests for xG extraction, missing values, and reconciliation. Full regression CI is running.
## First historical finished-match probe — 2026-12-27 (Europe/Istanbul)

GitHub Actions run `BSD historical shotmap probe` completed successfully at 03:12:15 Istanbul (UTC 00:12:15). Window: 2026-08-29 through 2026-12-26. The run sampled 15 finished matches, capped at three per target league, and retained only a sanitized summary.

Results:
- All five target leagues and 2026/27 season IDs resolved.
- 15/15 event details and 15/15 stats responses succeeded.
- 15/15 matches had non-empty shotmaps.
- 445 shot rows returned; all 445 carried a non-null xG value.
- Root `xg_estimated` was not true for any of the 15 matches (0 estimated-xG matches in this sample).
- 15/15 lineup responses were `confirmed` and contained lineups.
- Consensus odds were available for 15/15 matches.
- Unavailable-player/injury field was not known in these 15 detail responses (field absent/null); do not infer a clean injury list.
- No HTTP 429, no collector errors; 75 provider responses were stored temporarily and deleted after the run.

XG reconciliation from the first-pass numeric extractor: match-level xG total 49.0600 vs shotmap xG total 49.4774; total absolute difference 1.7498 across 15 matches. Nine of 15 were within 0.05; six were outside. This is a QA discrepancy, not a reason to overwrite either value. The current documentation says shot-level xG has per-shot measured/estimated flags and shootout rows should be excluded; the next pass now separates those states and reconciles only explicitly measured, comparable values.

Decision: BSD has passed the initial five-league historical shotmap coverage smoke test and is materially more useful than the prior failed candidate sources. It remains `EXPERIMENTAL / QUARANTINED` pending the stricter measured-xG reconciliation, event-level capture timing, upstream-rights clarification and full completeness tests. The 15 historical matches do not count toward the 100 prospective pre-match lock gate.

## Second-pass collector hardening

The collector now reads documented `stats.home.xg.actual` / `stats.away.xg.actual` shapes as well as numeric legacy values; reads `estimated` flags on team xG blocks and `xg_estimated` flags on individual shots; excludes `sit: shootout` attempts from regulation xG sums; separately counts measured, estimated and unknown-flag shots; and only reconciles totals when both the match aggregates and all priced shots are explicitly measured. Unit tests cover these branches. CI passed after this hardening in run #2114.
## Second measured-xG pass — 2026-12-27 (Europe/Istanbul)

Historical run #2 completed at 03:14:13 Istanbul with the strict provenance parser. The same 120-day window and 15-match cap returned:
- 15/15 finished matches with shotmaps; 445/445 shot rows had non-null xG.
- 445 measured shots, 0 estimated shots, 0 unknown shot-level provenance flags, 0 shootout rows in this sample.
- 15/15 match-level xG aggregates were explicitly marked measured.
- 15/15 matches eligible for measured-only xG reconciliation; 9/15 within 0.05. Sum of absolute per-match differences: 2.2572; shotmap xG total 49.4774, match aggregate total 47.5400.
- 15/15 confirmed lineups and consensus odds; unavailable-player detail field unknown in 15/15.
- No HTTP 429 or collector errors; raw payloads remained ephemeral.

The second pass strengthens the measured xG coverage result, but the six aggregate/shotmap discrepancies remain unresolved. BSD's docs warn that the team stats bag can lag shotmap for a few hours after full time and can retain differences even after settling. We therefore do not coerce one feed to the other. A new sanitized per-event/per-side audit is being added to isolate the discrepancies by match and side.

## New injury / squad availability route

Further documentation review found a more useful availability source than the event detail's `unavailable_players` field: `GET /api/v2/teams/{id}/squad/`. Each squad player can carry `availability` (`available`, `injured`, `doubtful`, `suspended`), `injury_type` and `injury_expected_return`. BSD says these statuses are refreshed several times daily from team news. Critically, `available` is the default and means 'not currently listed as missing', not medically confirmed fit. Academy/reserve players may appear in squads of 100+, so player-level filtering and careful status semantics will be needed.

The collector now resolves numeric home/away team IDs and fetches each distinct team's current squad once per run, caching the result. It counts availability categories without names, keeps missing/unknown distinct, and stores response hashes and retrieval timestamps privately. A separate upcoming-fixture squad probe is running. Historical finished-match squad responses must not be used as historical injury evidence; only prospectively captured snapshots before kickoff can qualify for pre-match features.

Documentation references: BSD events and xG semantics at https://sports.bzzoiro.com/docs/football/events/ ; squad availability at https://sports.bzzoiro.com/docs/football/teams-players/ .
## API quota correction

Current BSD conventions documentation states the free football API allowance is 7,500 requests per account per UTC day (since 2026-08-17), not the older 15,000/day figure found in earlier product copy. It also documents a separate cached-read burst limit of 25 requests/second (burst 110) per client IP. Our bounded probes remained far below the daily allowance and returned no 429. Use the current 7,500/day figure in all future planning.
## Per-league reconciliation breakdown — run #3

| League | Matches | Shots with measured xG | Matches within 0.05 | Sum absolute xG difference |
|---|---:|---:|---:|---:|
| Premier League | 3 | 81 | 2/3 | 0.0810 |
| La Liga | 3 | 78 | 3/3 | 0.0270 |
| Bundesliga | 3 | 100 | 1/3 | 0.1854 |
| Serie A | 3 | 74 | 2/3 | 0.2640 |
| Ligue 1 | 3 | 112 | 1/3 | 1.6998 |

Ligue 1 accounts for most of the observed difference in this 15-match sample. This is a prioritisation clue only, not proof of a league-wide defect; sample size is three matches per league. The next per-event audit will identify the individual match/side differences and whether a recently-finished snapshot or provider aggregation is responsible.
## Per-match xG discrepancy isolation — run #4

The sanitized per-match/per-side audit identified the six matches outside the 0.05 threshold. Values are measured-only on both sides (root `xg_estimated=false`, all shot flags `false`, no shootout rows):

| League | Event ID | Match home/away xG | Shotmap home/away xG | Absolute total difference |
|---|---:|---:|---:|---:|
| Premier League | 209703 | 0.97 / 2.07 | 0.8974 / 2.0747 | 0.0679 |
| Bundesliga | 213790 | 1.27 / 2.32 | 1.2827 / 2.2476 | 0.0597 |
| Bundesliga | 213785 | 0.97 / 2.47 | 0.9673 / 2.5921 | 0.1194 |
| Serie A | 210216 | 0.99 / 1.53 | 1.2616 / 1.5154 | 0.2570 |
| Ligue 1 | 210562 | 2.57 / 1.48 | 2.7741 / 2.2214 | 0.9455 |
| Ligue 1 | 210557 | 2.98 / 0.47 | 3.2079 / 0.9953 | 0.7532 |

The discrepancy is not just a single rounding effect. Ligue 1 events 210562 and 210557 dominate the total. The shotmap contains 38 and 41 priced shots respectively; the aggregate and shotmap side values diverge materially. Keep both raw measures independent and quarantine these rows from any training until further source clarification.

## Squad availability parser correction

The historical run #4 fetched 30 distinct team squad endpoints successfully (no endpoint errors), but the sanitized summary reported zero parsed players. This exposed a response-envelope mismatch: the collector handled top-level `results` / `squad` but not nested `data.squad`. Added nested `data.squad` and `data.players` parsing and tests; CI run #2134 passed after the parser fix. The old run's `teams_with_squad_availability=30` is therefore not accepted as proof of player-level coverage. A new upcoming-fixture probe is running with the corrected parser. Until it returns non-empty player rows, squad availability coverage remains unverified.
## First upcoming squad availability probe — parser gap found

Run #1 completed at 03:19:20 Istanbul. It sampled 25 upcoming fixtures (five per league), resolved all five current-season IDs, fetched 25 details/stats/odds, and queried 50 unique team squad endpoints without HTTP errors or 429s. It returned 13 predicted lineups and 12 missing/partial lineups; no confirmed XI was present in this 14-day window. Consensus odds were available for 25/25.

However, the squad endpoint responses were HTTP-successful but the collector parsed zero player rows. This was not accepted as no-availability coverage: the first run used a collector revision that did not handle the nested `data.squad` envelope. The parser now supports `data.squad` and `data.players`; unit tests cover both. A second upcoming probe is queued using the corrected parser. Until it returns non-empty player rows, current injury/availability coverage remains unverified.

## Corrected squad coverage and xG diagnostics — run #5 / upcoming run #2
Completed 2026-12-27 03:24 Istanbul (UTC timestamps: historical 00:21:51–00:23:49; upcoming 00:20:33–00:24:04).

### Upcoming squad availability (25 fixtures; 50 teams)
- All five 2026/27 league IDs resolved; 25/25 event details and stats available; 25/25 consensus odds; 0 HTTP 429 and 0 collector errors.
- Corrected nested-envelope parser returned 1,488 player rows from 50/50 team squad endpoints; 0 empty squads and 0 unknown availability statuses.
- Status counts: 1,275 available, 180 injured, 19 doubtful, 14 suspended. Injury type was present for 213 rows and expected return for 202 rows.
- This validates endpoint/parser coverage, not that every returned player belongs to the matchday first team. BSD's `available` is only “not listed as missing”, not confirmed fitness. Squad state is refreshed several times daily and must be captured prospectively with an observed timestamp before kickoff. Do not use the finished-match squad data as historical injury evidence.
- Lineups: 13 predicted, 12 missing/partial, 0 confirmed XI. Confirmed XI remains unavailable in this upcoming sample.

### Historical xG cross-check (15 matches; 445 shots)
- 15/15 shotmaps returned; 445/445 shot rows have non-null xG; all 445 flags were measured (0 estimated, 0 unknown); no shootout rows; 15/15 match-level xG aggregates present.
- Match aggregate vs shotmap: 9/15 matches within 0.05; sum absolute total difference 2.2572; aggregate xG sum 47.5400 vs shotmap 49.4774.
- Independent minute-bucket xG series vs shotmap: 15/15 within 0.05; total absolute difference 0.0120. This strongly suggests the shotmap and minute-series views are internally consistent, while the separate match-level stats aggregate is the discordant field for this sample. It does not yet prove which upstream representation is authoritative.
- Candidate repeated-shot-key diagnostics found duplicate keys in 10/15 sampled matches (16 repeated rows/keys across the sample); duplicate-row xG contribution sums are diagnostic only and were not subtracted. Several high-difference events also contain repeated keys, including Ligue 1 210562 (3 duplicate keys; duplicate xG sum 0.8669) and event 210557 (1; 0.0738). Duplicates also occur in low-difference matches, so this alone does not establish a deduplication rule. Across all 15 matches, the net shotmap-minus-match-aggregate xG difference is +1.9374, numerically close to the duplicate-row xG sum of 1.9386 (0.0012 apart). However, event-level direction and magnitude do not reconcile: subtracting duplicate contributions from each event leaves a summed absolute residual of 2.0010, and some discrepant matches have no duplicate keys. This near-equality is an aggregate coincidence worth investigating, not evidence that these rows are duplicates or safe to remove.
- No rows were deduplicated, rewritten or promoted. Keep the match-level aggregate and shotmap as separate source fields; quarantine xG for model training until BSD explains the duplicate-key semantics and the aggregate/shotmap discrepancies.

### Updated decision
- Squad endpoint/parser: coverage PASS for this bounded probe; matchday relevance and point-in-time pre-kickoff fitness remain unproven.
- Shotmap/minute-series consistency: diagnostic PASS on this 15-match sample.
- Match-level aggregate xG: QUARANTINED (6/15 outside tolerance).
- BSD overall: EXPERIMENTAL / QUARANTINED / RIGHTS CLARIFICATION PENDING. No production model feature, historical lock or prospective lock is approved by these tests. Historical sample does not count toward the 100 prospective pre-match lock gate.
- Raw payloads remain runner-local; sanitized summaries only are retained as short-lived artifacts. No 429s in these bounded runs.
