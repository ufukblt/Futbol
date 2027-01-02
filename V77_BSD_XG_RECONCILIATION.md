# V77 BSD xG Reconciliation

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v77/bsd-independent-validation-20270102

## Existing V65 evidence

- 15 matches had both match-level and shotmap xG.
- 8/15 were within absolute difference 0.05 (53.3%).
- Sum of absolute differences: 2.3034.
- Shotmap xG sum: 51.1892.
- Match-level xG sum: 51.1100.
- 464 shot rows carried non-null xG.

The aggregate sums being close does not establish per-match agreement.

## V77 status

The collector preserves measured, estimated and unknown shot flags separately and records home/away totals, duplicate candidates and shootout exclusions. Raw response hashing was corrected to cover exact HTTP body bytes.

## Remaining gaps

- At least 100 matches have not yet been inspected in a V77 run.
- Penalty/non-penalty xG is not yet independently classified and validated.
- Relative error and per-side acceptance bands are not yet reported.
- Duplicate key heuristic (home/minute/player) can flag legitimate same-minute attempts by the same player; it must be treated as a candidate, not definitive duplication.
- Own-goal treatment and provider aggregation definitions remain unknown.
- No explanation is assigned to any individual discrepancy without evidence.

No xG series is approved for model training or blended with another provider.
