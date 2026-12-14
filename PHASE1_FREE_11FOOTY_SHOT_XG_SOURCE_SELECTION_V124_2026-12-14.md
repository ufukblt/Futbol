# V124 — Free five-league shot-xG source selected
Date: 2026-12-14
Repository: ufukblt/Futbol

## Decision
Select the public 11footy dataset as the first no-subscription, downloadable shot-level xG source for PRIVATE NON-COMMERCIAL research and internal model validation. Do not use it in a commercial service, publish or redistribute its raw data, or assume any right beyond CC BY-NC 4.0.

Official repository: https://github.com/fm-devlab/11footy-dataset
Official release: https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10
License file: https://github.com/fm-devlab/11footy-dataset/blob/main/LICENSE

## Why selected
The publisher README describes a free dataset rebuilt after each match round, covering the five top European leagues, second divisions, UEFA club competitions and national teams. It contains matches, events, shots, line-ups and team statistics.
- shots has tracked and commentary layers.
- tracked shots in the five top leagues include pitch position and context.
- Each shot has the provider's own xG value.
- Event play-by-play includes attempts, fouls, corners and offsides.
- Team statistics include shots, shots on target, corners, fouls, cards, possession and other fields.
- Dataset uses SQLite and CSV distributions.
- Unknown values are empty/NULL, not zero.
- SHA256SUMS and SHA256SUMS.sig are published for release verification.

## Latest release inventory inspected
Tag: 11footy-2026-11-10
Published: 2026-11-11
The five league CSV ZIPs are available as separate release assets:
- England Premier League: 32.26 MB, SHA-256 1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f
- Spain La Liga: 34.61 MB, SHA-256 fec44a4ae8114758dbae3b8ab48ea3a935b4237fa49b76cb8416d304225ad190
- Germany Bundesliga: 27.31 MB, SHA-256 e22ea9b5e6ad57adf9c1f2a578dec0522430e4c23f219a10840812b2a6efb70f
- Italy Serie A: 35.72 MB, SHA-256 58f473c1eba5bd7c291a6380dadd3aba8ae67a47d17b92828e6f9b5a3b50b0c6
- France Ligue 1: 31.71 MB, SHA-256 8b6560f4c91b97eadb9c7e84068e060520be0337c735826b1adf8789ef057281

These are publisher-reported GitHub release asset digests. They have NOT yet been downloaded and independently recomputed in this project. No ingestion or match counts are claimed by this report.

## License boundary
The repository's own LICENSE explicitly grants CC BY-NC 4.0. It permits sharing/adapting for non-commercial purposes with attribution, changes indicated, and no commercial use.
- Permitted target: private, non-commercial research/model QA, subject to the license.
- Prohibited without separate written permission: commercial model/service use and redistribution for commercial purposes.
- Always credit "11footy" and retain license notices.
- Do not publish raw data or derived database exports.
- If the project becomes commercial, stop using this source unless the publisher grants a separate written license.

## Integration design
1. Download only the five league-specific CSV ZIP assets, not the 267 MB all-in-one archive.
2. Verify each archive against the publisher digest above and verify the release SHA256SUMS signature/manifest.
3. Load into isolated provider namespace 11footy_private_nc, never into XGMind/PitchAPI tables.
4. Normalize tracked shot rows; preserve commentary-only rows separately and do not fabricate coordinates.
5. Aggregate shot xG by match/team to create an independent 11footy team-xG view.
6. Exact-match join to canonical fixtures using country, competition, season, kickoff/date and team IDs/names; unresolved joins remain unmatched.
7. Compare 11footy aggregate xG with XGMind and other providers only on exact overlapping matches. Report MAE, bias, correlation, coverage and outliers per league/season. Do not blend providers.
8. Keep all historical post-match shot data out of pre-match input features. It may be used as training/validation labels or post-match QA only, with temporal split safeguards.
9. For genuine pre-match inputs, use only prospective snapshots captured before kickoff with UTC timestamp and raw payload hash.

## Immediate implementation status
- Repository and license inspected: PASS.
- Five league release assets and publisher SHA-256 values inspected: PASS.
- Actual asset download: NOT YET DONE.
- Independent SHA-256 verification: NOT YET DONE.
- Schema/row-count/coverage audit: NOT YET DONE.
- Supabase ingestion: NOT YET DONE.
- Model use: NOT APPROVED until the above technical checks pass; any use remains private/non-commercial only.

## Phase 1
This source provides a credible free non-commercial shot-xG path without OpenPlay. It does not by itself satisfy prospective pre-kickoff data capture, rights for commercial use, or Phase 1 lock/backtest closure. Phase 1 remains OPEN.
