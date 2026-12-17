# V172 — XGMind historical xG validation status

Date: 2026-12-17  
Status: Retrospective QA evidence only. No model promotion. Phase 1 remains OPEN / HOLD.

## Static 2025/26 prior-only xG test

The integrated workflow generated an isolated QA copy from the canonical workbook and a pinned XGMind archive. The QA copy:
- Appended 1,750 2025/26 XGMind match rows (PL 379, La Liga 379, Bundesliga 306, Serie A 380, Ligue 1 306).
- Cleared all current-season xG fields so target-match xG could not leak into predictions.
- Added 12 XGMind source-name aliases in the QA copy only.
- Left the canonical workbook SHA-256 unchanged.

The three chronological, same-day-cluster-preserving validation windows met the 20-prediction-per-league minimum for Form, xG and Harman50. This is a static prior-only model variant: each 2026/27 target uses only the completed 2025/26 XGMind xG history. It is not a dynamic current-season xG model and is not PIT evidence.

Overall results:

| Model | Matches | Log loss | Brier | 1X2 accuracy | Exact score | Top-3 | Within one goal |
|---|---:|---:|---:|---:|---:|---:|---:|
| Form | 481 | 1.188187 | 0.700428 | 44.28% | 8.32% | 24.53% | 49.69% |
| XG static prior | 300 | 1.073151 | 0.647825 | 46.00% | 7.67% | 26.33% | 58.00% |
| Harman50 | 300 | 1.081732 | 0.649390 | 48.00% | 8.67% | 26.00% | 60.33% |

Paired bootstrap:
- XG vs Form log-loss delta: -0.0994; 95% CI [-0.256454, 0.024003] (crosses zero).
- Harman50 vs Form log-loss delta: -0.0908; 95% CI [-0.192980, -0.029754] (excludes zero).
- Brier intervals remain inconclusive.

These results support retaining the static-prior XG and Harman50 candidates for further testing, but do not justify coefficient changes or model promotion. The XGMind dataset's upstream raw-data rights chain remains unverified; the dataset-level CC BY 4.0 declaration is not sufficient for production clearance.

## Rolling 30-day delayed xG test

The first rolling test applied XGMind's documented 30-day public-archive delay and required exact score cross-checks. It yielded 311 XG/Harman predictions overall, but per-league/per-window minimums failed. The main cause was that the prior-season cross-check used only the current-team-filtered workbook subset, not the full five-league OpenFootball result archive.

The follow-up implementation in PR #52 changes only the QA pipeline:
- Cross-check 2025/26 XGMind rows against the full OpenFootball CSV.
- Cross-check 2026/27 XGMind rows against current canonical workbook results.
- Use the alias-expanded XGMind QA copy for source-name reconciliation.
- Preserve the strict 30-day availability cutoff, exact score matching and same-day exclusion.
- Correct the static-prior workflow report-copy command so its generated JSON evidence is retained.

The rolling test must be rerun before its coverage can be reconsidered. Even a successful 30-day lag test remains a provider-lag proxy, not record-level PIT proof.

## Phase 1 decision

- Form historical three-window coverage: PASS.
- Static XGMind prior-only xG/Harman historical three-window coverage: PASS.
- Rolling 30-day XGMind xG/Harman coverage: FAIL in first run; corrected cross-check implementation pending rerun.
- Upstream XGMind provenance/licensing: UNVERIFIED for commercial production.
- Prospective locks and source snapshots: separate gate; no effect on this historical QA result.
- Phase 2 remains closed.
