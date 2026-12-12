# V64 xG Source Audit

## Current state
- The persisted 2026-12-12 normalized source snapshot contained zero verified populated xG/xGA observations.
- XGMind is a historical, lagged dataset; it is not suitable for a fresh pre-match snapshot at the required matchday cadence.
- 11footy supports historical shot-level research, but its CC BY-NC 4.0 terms prevent treating it as a general commercial production source.
- StatsBomb Open Data covers selected competitions/seasons, not the complete current five-league fixture universe.
- No licensed, current, automated five-league xG provider payload was retrieved in this V64 run.

## Data policy
Home/away xG and xGA remain source-specific. Penalty, non-penalty, open-play and set-piece components remain separate fields. No provider values are averaged. Missing xG remains NULL/UNKNOWN. Post-kickoff data cannot be used in a pre-match feature snapshot.

## Readiness
**NOT READY — HOLD.** No xG model promotion is authorized. The previous V32–V40 research comparisons remain retrospective research results and are not proof of a current prospective feed.
