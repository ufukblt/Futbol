# V40 — Canonical workbook integrity audit

**Audit date:** 2026-12-13  
**Source:** `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`  
**Method:** Read-only workbook inspection; league-scoped canonical team aliases; SHA-256 recorded.

## Result

| Check | Result |
|---|---:|
| Match rows | 529 |
| Unique canonical fixture keys | 529 |
| Duplicate fixture keys | 0 |
| Invalid rows | 0 |
| Missing required fields | 0 |
| Missing/invalid home-away xG pairs | 0 |
| Unmapped team rows | 0 |
| Conflicting source aliases | 0 |
| Match completeness control rows | 529 |
| Match completeness status | 529 `OK` |
| Source-missing rows | 0 |

**Date range:** 2026-08-15 to 2026-11-21.

## League coverage

| League | Matches | Canonical teams observed | Expected teams | Check |
|---|---:|---:|---:|---|
| Premier League | 107 | 20 | 20 | PASS |
| La Liga | 124 | 20 | 20 | PASS |
| Bundesliga | 88 | 18 | 18 | PASS |
| Serie A | 114 | 20 | 20 | PASS |
| Ligue 1 | 96 | 18 | 18 | PASS |

## Known missing optional statistics

The following optional shot fields are blank in 29 match rows each: home shots, away shots, home shots on target, away shots on target. They remain missing; no zero imputation was applied.

## Integrity fingerprint

`SHA-256: 20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`

Three locally materialized copies of the canonical workbook had the same SHA-256. The workbook was opened read-only and was not modified.

## Reproducibility

The repository now includes:
- `audit_canonical_workbook.py` — read-only workbook auditor.
- `test_audit_canonical_workbook.py` — synthetic workbook tests for valid data, duplicate fixtures, unmapped teams, invalid xG, alias conflicts and read-only behavior.

Run locally:

```bash
python audit_canonical_workbook.py --workbook PATH_TO_CANONICAL_WORKBOOK.xlsx --out canonical_workbook_audit.json
python -m unittest -v test_audit_canonical_workbook.py
```

The tests are included in both Python regression CI and Offline Model QA.

## Scope limitation

This proves internal workbook structure, alias coverage and consistency only. It does not independently verify the truth of the upstream provider data, prove xG-source independence, or certify current-season live coverage. Those remain separate source/provenance and prospective-validation gates. Model release remains **HOLD**.
