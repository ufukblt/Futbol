# V127 — XGMind xG provenance and licensing gate reassessment
Audit date: 2026-12-14 UTC
Repository: ufukblt/Futbol
Decision: HOLD — full 25,596-row xG archive is not cleared for production or commercial model training.

## 1. What is actually claimed
The current GitHub README for `ddzyx/xgmind-football-xg-dataset` claims:
- CC BY 4.0 for the repository dataset.
- A 30-day-lagged open archive with 25,596 completed fixtures and non-null home/away xG.
- The data are compiled from publicly available sports statistics and processed by XG Mind Data Engine.
- Fresh pre-match data are available through a separate QiuXiaoCe live API.

Source: https://github.com/ddzyx/xgmind-football-xg-dataset

## 2. License evidence is inconsistent / incomplete
- GitHub repository metadata returns `license: null`.
- Repository root currently contains README.md and data/ only; a root `LICENSE` file is absent (GitHub contents API returns 404 for LICENSE).
- The README's CC BY 4.0 badge is a claim, but no repository license file is available to establish the full archive's exact grant and scope.
- XG Mind's public Open Datasets page says its listed datasets/notebooks are CC BY 4.0 and allows commercial adaptation with attribution. However, the page specifically enumerates a prediction-ledger CSV, a Premier League season xG audit CSV, and a calibration notebook; it does not unambiguously identify the full 25,596-match GitHub CSV/Parquet as one of those deposited files.
- XG Mind's Terms of Service separately say website content is for personal, non-commercial reading; automated scraping, bulk reproduction and republishing reports without written permission are prohibited; report text and data compilations are described as the site operator's property.
- These statements may apply to different materials, but the current public documentation does not resolve which license governs the full historical xG archive and its underlying provider data.

References:
- Open datasets hub: https://xgmind.com/data/
- Terms: https://xgmind.com/terms/
- GitHub repository: https://github.com/ddzyx/xgmind-football-xg-dataset

## 3. DOI / release-scope mismatch
The repository README links Harvard Dataverse DOI `10.7910/DVN/IJ84J8` as its academic citation. The public NLM Dataset Catalog record for that DOI describes 4,000 completed fixtures, of which 3,811 have non-null xG, across major European competitions. The current GitHub README describes a 25,596-row xG archive.
- DOI record: https://datasetcatalog.nlm.nih.gov/dataset?q=0003511337
- GitHub README: https://github.com/ddzyx/xgmind-football-xg-dataset

Until a versioned manifest maps the DOI deposit, GitHub CSV/Parquet and daily updates to exact file hashes and license terms, the DOI must not be treated as proof that the full current 25,596-row file is deposited under the same grant.

## 4. Upstream xG provenance is not disclosed sufficiently
XG Mind's methodology page states that fixtures, standings, squads and injury data come from professional sports data providers and that team-level xG/xGA and other advanced metrics are synchronized daily from a second independent provider. It does not name either provider or identify the xG model/version, per-match source IDs, raw source payload, or source-level license.
- Methodology: https://xgmind.com/methodology/

The current archive exposes team-level `xg_home` and `xg_away`, not shot-level xG or an event-level xG model. The historical results comparison in V125 does not validate xG accuracy.

## 5. Technical facts already verified
- Full downloaded XGMind CSV: 25,596 rows; SHA-256 `705ea2c9d484356ec9b7afebb23986dfa075142d2b37a6a8781aa5c7518c2a9a`.
- Exact five-league country/competition subset: 6,719 rows.
- Same-name foreign competition rows: 882 (Brazil Serie A 825; Austria Bundesliga 51; Ukraine Premier League 6), exactly matching the V123 quarantine count.
- V125 independent results reconciliation passed with explicit missing/playoff/administrative-award exceptions.
- None of these checks establishes upstream xG provenance or rights.

## 6. Required clearance package before promotion
Obtain a written, attributable response from XG Mind / the data owner that confirms:
1. The exact license applying to the 25,596-row CSV and Parquet archives, including version and file hashes.
2. Whether commercial model training, feature engineering and derived predictions are permitted.
3. Whether use in a football prediction product that may inform betting decisions is permitted.
4. Whether raw data, transformed data, embeddings, model weights, or derived statistics may be retained or redistributed, and under what conditions.
5. The identity of the upstream xG provider(s), their model/version, collection method, per-match provenance and upstream license rights.
6. Whether the 30-day-lag archive is historical/post-match only; for any claimed pre-match feed, the exact field-level observation timestamp and proof that each observation predates kickoff.
7. A versioned manifest connecting the GitHub archive, Harvard Dataverse deposit and any other mirror.

## 7. Decision
- Status: `RIGHTS_UNVERIFIED` and `UPSTREAM_XG_PROVENANCE_UNVERIFIED`.
- Do not use the full XGMind archive for commercial model training, production predictions or redistribution until the clearance package is obtained.
- Keep the already-downloaded archive restricted to integrity/reconciliation evidence; do not publish raw rows or derived xG exports.
- Continue independent results/fixture use only where its own source rights are separately established.
- No source blending, coefficient changes, or Phase 2/3 transition.
