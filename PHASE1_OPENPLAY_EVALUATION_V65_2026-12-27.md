# OpenPlay source evaluation — V65
Research date: 2026-12-27 (Europe/Istanbul, UTC+3)
Status: **QUARANTINED — historical research candidate only; no production ingestion**

## 1. Repository identity

The newly surfaced `lmmaster/openplay` repository is not the authoritative project to integrate. Its README identifies the dataset maintainer as Noah Bair, and its LICENSE explicitly attributes the data to `openplay (Noah Bair)` and links to `https://github.com/nlbair/openplay`. Treat `nlbair/openplay` as the canonical upstream and `lmmaster/openplay` as a non-authoritative mirror/copy until repository ownership and provenance are independently established. Do not build an ingestion dependency on the mirror.

Canonical references:
- https://github.com/nlbair/openplay
- https://github.com/nlbair/openplay-py
- Mirror encountered during discovery: https://github.com/lmmaster/openplay

## 2. Technical value

The published v0.1.0 snapshot reports:
- Five target leagues: Premier League, La Liga, Serie A, Bundesliga, Ligue 1.
- Seasons: 2014/15 through 2025/26; **no 2026/27 current-season data**.
- League event coverage: PL 4,556/4,560; La Liga 4,559/4,560; Serie A 4,549/4,561; Bundesliga 3,670/3,672; Ligue 1 4,229/4,236.
- 26,536 matches with events, about 41.6m events, and 669,404 shots in the data dictionary.
- Match, event, shot, lineup, player-match and team-match tables; per-shot xG; shot situation, penalty/shootout flags, coordinates, shot result, and xG model label.
- Player-match stats include xG and npxG. Shot-level xG is described as the publisher's own model; own goals and shots from a team's own half have no xG.
- Published missing-match and known-data-issue files exist. The README reports 39 matches without event data and 58 matches with known event/lineup/score issues.

Potential use: an independently labelled historical xG/event benchmark, feature engineering research, and historical model diagnostics. It must remain a separate provider/model stream and must not replace XGMind, 11footy, PitchAPI, Open-Matchday or any other source.

## 3. Timestamp and pre-match limitations

The dictionary exposes `matches.scraped_at` as the time the match page was saved (UTC). That is a post-match collection timestamp for a completed historical snapshot, not proof of when an injury, lineup or xG value first became available before kickoff. The dataset is explicitly a static snapshot, not a live feed. Therefore:
- It cannot create eligible prospective pre-match locks.
- Historical lineups are post-match facts and cannot be treated as pre-match confirmed XI snapshots.
- Do not backfill pre-match states from final match data.
- No record from this dataset counts toward the 100-lock Phase 1 gate.

## 4. Rights and provenance gate

The repository's CC BY 4.0 notice says the published files may be shared/adapted, including commercially, with attribution. However, the same LICENSE says the underlying match event data was collected from public WhoScored match pages displaying the Opta feed (Stats Perform), and that OpenPlay is not affiliated with or endorsed by those parties.

This creates an upstream-rights question. A downstream CC BY 4.0 declaration does not by itself establish that the publisher had authority to license all underlying Opta/Stats Perform event data for our intended private betting-model training and long-term storage. Until the provider and relevant rights holders clarify this in writing:
- No production model training or deployment use.
- No public redistribution or mirroring.
- No import into the canonical archive or main model feature tables.
- Keep the dataset isolated and label it `RIGHTS_CLARIFICATION_PENDING`.

## 5. Data-quality checks required before any research import

If rights are clarified, first perform a read-only isolated QA on a small sample, then expand:
1. Verify the release tag and every downloaded file against the publisher's `checksums.json` / `SHA256SUMS.txt`; retain the exact manifest and our own SHA-256 values.
2. Reconcile each league-season's match count with official fixtures/results; preserve `known_gaps.csv` and `data_issues.csv` exclusions.
3. Check duplicate match IDs, duplicate event IDs (including `event_id_sub`), team orientation, match dates, scores and 90-minute vs extra-time score fields.
4. Recompute match-team xG from eligible shot rows and reconcile against player/team match aggregates. Exclude shootout kicks, own goals and documented xG-null shots appropriately; never coerce null xG to zero.
5. Profile shot-level xG null rates, situation labels, penalties, blocked shots, and per-league/per-season completeness.
6. Compare OpenPlay xG only against OpenPlay's own aggregates and separately against other providers as a diagnostic. Never merge or overwrite another provider's values.
7. Run chronological walk-forward historical diagnostics only after the rights gate, with all five leagues reported separately and no post-kickoff data represented as pre-match input.

## 6. Decision

**Useful technically for historical research; not useful for live 2026/27 collection or prospective lock generation.** Its biggest value is a broad, shot-level, independent historical xG/event benchmark. Its biggest blockers are upstream Opta/WhoScored rights and the lack of point-in-time pre-match snapshots.

Phase 1 remains **HOLD**. This evaluation does not alter the 529-match archive, model coefficients, provider data, historical locks, PR #62, or the main branch.
