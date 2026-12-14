# PHASE 1 — Source discovery and eligibility register (V109)
Date: 2026-12-14

Purpose: identify the best verifiable sources for every open Phase 1 blocker before attempting further integrations. This register separates source availability from data quality, point-in-time validity, and legal permission.

## Executive decisions

| Need | Best candidate(s) | Current decision | Why |
|---|---|---|---|
| Five-league historical shot xG | Understat; OpenPlay; PitchAPI archive | Candidate, not production-approved | Understat covers top five and shot-level xG, but public terms/commercial reuse not clearly granted. OpenPlay is rich historical event data but release endpoint returned 404 in prior run and upstream rights need review. PitchAPI free archive is current+previous season only. |
| Historical xG benchmark / match xG | XGMind; Harvard Dataverse record | Research-only, provenance review | Public repo claims CC BY 4.0 and 30-day lag, but source chain and individual xG provenance are insufficiently transparent. Dataverse record describes a benchmark subset (4,000 fixtures; 3,811 with xG), not the full repo archive. |
| Current/next-season shot xG and live pre-match capture | PitchAPI | Preferred technical candidate; legal scope still confirm | Official docs claim 77 competitions, 44 endpoints, shot-level xG and xGOT, free tier 15,000/day and 600/min, current + previous season. Terms dated 2026-12-11 broadly permit commercial use, redistribution and derivative works. However the prior registry noted a separate football-data-api betting-integration disclaimer. Obtain written confirmation that this exact API and model-training workflow are covered before using in any betting-related product. |
| Independent event-data archive | OpenPlay | Retrieval remediation candidate | Release describes 26,536 in-scope matches, 41.6m events and 669k shots with xG, CC BY 4.0 attribution. The standard GitHub release metadata/assets endpoint returned 404 in prior runs. openplay-py has a release downloader using the checksums manifest and release asset URLs; test that route before writing off the source. |
| Alternative broad historical data | 11footy | Exclude from commercial / betting-model training | README explicitly states CC BY-NC 4.0 for non-commercial use. Rich schema and five leagues, but non-commercial license is incompatible with commercial use; do not ingest absent separate permission. |
| Selected competition event data | StatsBomb Open Data | Research-only supplementary set | Official repo makes selected competitions/seasons available for research; not complete five-league coverage. Cite StatsBomb and logo when publishing. Do not assume commercial or model-training rights beyond stated research permission. |
| Match results / odds fallback | football-data.co.uk | Private personal/academic use only; reject commercial automated training | Site policy limits use to private individuals' personal betting or academic research, manual or very light automated access, and expressly excludes commercial or AI training projects. |

## Verified facts and constraints

### XGMind
- Public GitHub README claims CC BY 4.0, historical archive, anonymized QXC identifiers, match-level home/away xG and 30-day lag.
- Harvard Dataverse catalog record (DOI 10.7910/DVN/IJ84J8) describes a separate benchmark record of 4,000 fixtures, 3,811 with non-null xG; do not conflate that deposit with the repository archive.
- Our Supabase audit found country+league_code necessary to avoid label collisions, 882 foreign competition rows quarantined, and candidate-clean view not certified.
- Match-level xG only; no shot-level xG. Historical pre-match capture not demonstrated.
- Decision: keep rows quarantined/candidate-only; no model training or public redistribution until upstream provenance and rights for underlying source data are resolved.

### OpenPlay
- Official README/release claims 26,536 in-scope matches from 2014/15–2025/26, 41.6m events, ~669k shots with xG, five top leagues and CC BY 4.0 attribution.
- Previous workflow: GitHub release metadata API returned 404; documented checksums asset URL also returned 404.
- Supported Python client openplay-py downloads the checksums manifest and files from the release; its _data.py supports a local data directory and checksum validation. This is a concrete alternate retrieval path to test.
- Decision: do not infer data quality or rights from CC BY alone; verify upstream source rights and checksum. Keep ingestion disabled until retrieval and issue/coverage audits pass.

### PitchAPI
- Official docs: read-only REST API, 77 competitions, 44 endpoints, shot-level xG/xGOT, free 15,000 requests/day, 600/min, 60/min live snapshot; free archive current + previous season, paid archive back to 2021.
- Official terms updated 2026-12-11 state commercial/internal/research/publishing/redistribution and derivative use permitted without attribution; provider says it does not claim ownership of third-party competition data.
- Prior internal run 49242530310 fetched 572 shot records with non-null xG from 23 upcoming fixtures, but stored match xG snapshots were not proven pre-kickoff; 0 forecast-ready records and 0 locks. Historical snapshots had observed_at after kickoff and must not be used as pre-match features.
- Decision: use only genuinely timestamped pre-kickoff snapshots for future matches. Keep source xG fields provider-specific. Written confirmation required on betting-related product/model-training scope because prior documentation referenced a football-data-api betting-integration restriction; current broad terms alone do not resolve that contradiction.

### Understat
- Publicly accessible shot-level xG for the five big leagues from 2014/15 onwards; fields include xG, shot coordinates, player, situation and result.
- It uses its own xG model. Do not merge values into XGMind, PitchAPI or StatsBomb xG columns.
- No clear official public license/commercial grant was found; scraper library license does not license underlying Understat data.
- Decision: technical research candidate only, not production/training eligible until provider terms/permission are confirmed.

### StatsBomb Open Data
- Official GitHub says selected competitions are made available for research; events, lineups and selected 360 data are JSON. Publication must credit StatsBomb and use its logo.
- Coverage is selective, not a continuous full five-league dataset.
- Decision: separate research benchmark only; do not assume commercial use or unrestricted model training.

### 11footy and football-data.co.uk
- 11footy offers event, shot xG, lineups and stats across five leagues; README explicitly licenses dataset CC BY-NC 4.0.
- football-data.co.uk policy excludes commercial or AI data-training projects and heavy automated retrieval.
- Decision: exclude both from commercial model-training pipeline.

## Implementation plan
1. PitchAPI: isolated pre-kickoff capture test using future fixtures; record UTC capture time, provider match ID, kickoff, response hash, schema version and key ID (never key). Reject unless captured_at < kickoff_utc. Obtain written confirmation on betting/model-training scope.
2. OpenPlay: test openplay-py's release/checksum downloader in a manual GitHub Actions job. If assets remain unavailable, request corrected release asset URL. Keep raw payload private and derived outputs attributed.
3. XGMind: request source-level provenance, original source per xG row, calculation/model version, upstream terms and explicit model-training/commercial permission. Keep quarantined rows unchanged pending reply.
4. Understat: request written permission or explicit data license before extraction. If unavailable, do not automate scraping.
5. StatsBomb: isolated research benchmark only, within published research terms and selected coverage.
6. 11footy / football-data.co.uk: exclude from commercial or AI training.
7. Independently audit official 2026/27 rosters and 2025/26 secondary-only lists.

## Phase 1 blockers still open
- No source yet combines five-league historical shot-level xG, demonstrably lawful commercial/model-training rights, and point-in-time pre-match snapshots.
- OpenPlay archive not successfully downloaded/ingested.
- XGMind upstream provenance and training rights unresolved.
- PitchAPI future pre-kickoff snapshots not accumulated; previous post-kickoff snapshots unusable for pre-match.
- Canonical workbook not in private-model-vault.
- Prior audit: 9 authentic locks (target 100, at least 20 per league).
- Three chronological walk-forward windows per league not completed.

## References
- XGMind repo: https://github.com/ddzyx/xgmind-football-xg-dataset
- XGMind Dataverse DOI: https://doi.org/10.7910/DVN/IJ84J8
- OpenPlay repo/release: https://github.com/nlbair/openplay ; https://github.com/nlbair/openplay/releases/tag/data-v0.1.0
- OpenPlay Python downloader: https://github.com/nlbair/openplay-py/blob/main/src/openplay/_data.py
- PitchAPI docs: https://pitchapi.dev/docs
- PitchAPI pricing: https://pitchapi.dev/pricing
- PitchAPI terms: https://pitchapi.dev/terms
- Understat: https://understat.com/
- StatsBomb Open Data terms: https://github.com/hudl/open-data
- 11footy dataset/license: https://github.com/fm-devlab/11footy-dataset
- football-data.co.uk fair use: https://www.football-data.co.uk/contact.php

## Gate
This is a source discovery and eligibility decision register, not proof of integration or data quality. Phase 1 remains HOLD. Do not promote provider data to production or training until relevant gates pass.