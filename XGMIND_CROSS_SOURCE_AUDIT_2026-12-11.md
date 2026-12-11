# XG Mind independent xG cross-source audit — 2026-12-11

## Scope and provenance

- Canonical workbook: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`
- Canonical workbook SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`
- XG Mind source commit: `44b222504a25d5ae87edd895ca521be35d19ca4a` (2026-12-10 20:30 UTC)
- Source CSV SHA-256: `7586f5e1cf70f32f760f464d64ae0644d1d16118e3dc9821a9b634cbbd2be874`
- GitHub Actions pinned competition-filter run: [48857505902](https://github.com/ufukblt/Futbol/actions/runs/48857505902)
- Downloaded artifact digest: `sha256:ef050fe837342ebab48082817e19a2e3b2bdc6f136ca73b7b8b36348315c9b1e`
- License: CC BY 4.0 as stated by the source README; attribution retained.

## Competition contamination filter

The raw source contains 25,523 rows. League text is not a sufficient competition identifier: examples include Austrian clubs under the `Bundesliga` label, Brazilian clubs under `Serie A`, and Dynamo Kyiv under `Premier League`.

The pinned roster filter admitted a row only if both team names were present in the canonical league-specific roster. It accepted 2,059 rows and rejected 23,464. Accepted rows had no missing xG fields.

| League label | Accepted rows | Latest accepted match date |
|---|---:|---|
| Premier League | 712 | 2026-11-08 |
| La Liga | 165 | 2026-11-08 |
| Bundesliga | 240 | 2026-11-07 |
| Serie A | 711 | 2026-11-08 |
| Ligue 1 | 231 | 2026-11-07 |
| **Total** | **2,059** | |

This is deliberately conservative. It can reject legitimate fixtures when source naming differs from the canonical roster. A same-named club pair in a foreign competition cannot be ruled out solely by club names if the provider omits a stable competition identifier; exact fixture date, home/away identity, and score checks are therefore also required before a canonical match join.

## Join to the 529-match canonical archive

The filtered source was compared against the private canonical workbook using league, date, home team key, away team key, and full-time score. Only exact, uniquely resolved league-scoped aliases were used.

| League | Score-matched overlap | Home xG mean absolute difference | Away xG mean absolute difference |
|---|---:|---:|---:|
| Premier League | 72 | 0.2693 | 0.2439 |
| La Liga | 14 | 0.2600 | 0.2569 |
| Bundesliga | 29 | 0.2365 | 0.2337 |
| Serie A | 79 | 0.2859 | 0.1982 |
| Ligue 1 | 25 | 0.2458 | 0.1811 |
| **Total** | **219** | **0.2677** | **0.2197** |

- 219 fixtures matched on exact fixture key and full-time score.
- 0 score conflicts among those matches.
- 1,840 mapped filtered-source rows did not have a matching fixture key in the 529-match canonical archive; these are not treated as score errors.
- No canonical rows were changed.

The xG differences above are **inter-provider disagreement**, not model error and not proof that either provider is more accurate. xG is an estimate, not an observed ground-truth field. The sample is a source-overlap audit, not a prospective forecast test.

## Decision

**Research-only / HOLD.** XG Mind remains an independent historical source for provider-agreement checks. Its README states a 30-day lag for open distribution and the latest date observed here is 2026-11-08, so it is not a current December pre-match xG feed. It must not replace the canonical xG series or enter Form, xG, or Harman50 production inputs until separate chronological model validation is completed.
