# V137 — New xG archive candidate: Sports Data Vault
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD. No model inputs activated.

## Main finding

Sports Data Vault is the strongest newly surfaced candidate for an additional current-season xG and shot-level archive to test independently.

Official pages:
- Dataset/pricing: https://www.sportsdatavault.com/en/data/
- Terms/data licence: https://www.sportsdatavault.com/en/terms

## What the provider states

- Europe's top five leagues are complete back to August 2025; every competition it lists is complete from September 2026.
- xG, xG conceded, xGOT, xA, per-shot xG/xGOT, shot maps, player statistics and match events are offered for major leagues.
- 2026/27 file snapshot built 2026-12-14 lists 24,289 xG games and 114,318 xG shots across all covered competitions. These are provider-wide totals, NOT five-league counts.
- 2025/26 file lists 6,463 xG games and 142,597 xG shots provider-wide.
- Raw daily snapshots are listed for 2026-09-03 through 2026-12-13.
- Free sample: last 7 days. Full archive US$99 one-off; single season US$19; current-season monthly access US$10/month with daily rebuilds and raw snapshots.
- Terms license purchased files for the purchaser's own research and internal analysis; derived models/aggregate statistics not reproducing substantial data are stated to belong to purchaser. Redistribution/resale/sublicensing/publication/re-hosting of files or substantial portions is prohibited.
- Provider says data is collected from publicly accessible web pages and public market APIs, is supplied as-is without warranty, and it is not affiliated with or licensed by Livescore or other underlying sources.

## Critical caveats

1. The provider's statement that the five leagues are complete is about match statistics; exact xG rows by league and season were not enumerated on the page. Do not assume every match has xG.
2. Upstream source and data-rights chain are not established. The provider explicitly disclaims affiliation/licensing by underlying sources.
3. The page includes minute-by-minute in-play xG ticks. These are post-kickoff and MUST NOT be used in pre-match features or locks.
4. The public terms say internal research, but do not expressly grant model-training, betting-product or commercial service use. Obtain written clarification.
5. No sample file downloaded, parsed, hashed or checked against the 529-match workbook in this audit.

## Decision

Register as a conditional internal-research candidate only. Do not make it a production source, do not blend with XGMind/11footy/PitchAPI/Understat/StatsBomb, and do not upload raw data to the public repository.

### Next validation sequence
1. Inspect the free 7-day sample before any purchase.
2. Count xG games by the five canonical leagues and season; check missing fixtures and team naming.
3. Verify xG field definitions and per-shot records against source docs; determine whether xG and xGOT are provider-derived or upstream copied.
4. Check raw snapshot timestamps to determine whether any true pre-kickoff feature is present. Post-match xG remains historical target/analysis only.
5. Ask the operator in writing about upstream rights, model training, internal prediction/betting research, derived model ownership and retention.
6. Only after checks pass, add an isolated adapter and run a non-production parity audit.

## Other free source finding: StatsBomb Open Data

The official Hudl repository provides JSON competition, match, event and lineup files for selected competitions/seasons, with attribution requirements for published research. It is not a complete five-league current-season feed. Use only where exact competition/season is present in competitions.json; do not infer five-league completeness from the repository name. Official repository: https://github.com/hudl/open-data

## Existing workflow verification

V136 related GitHub Actions runs 49328563818 and 49328556679 completed successfully. No source data was added to the model and no coefficients changed.
