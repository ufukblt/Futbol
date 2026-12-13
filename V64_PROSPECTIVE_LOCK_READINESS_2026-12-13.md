# V64 — Prospective lock readiness snapshot

**Assessment time:** 2026-12-13 10:56:36 UTC (13:56:36 Türkiye)  
**Source evidence:** main-branch scheduled snapshot captured 2026-12-13 06:56:35 UTC; not a live run of the V64 remediation branch.

## 1. Upcoming fixture inventory

- The persisted normalized inventory contains 1,752 season fixtures and 11,090 source observations.
- ESPN-reconciled future fixtures remaining after the assessment time and within the 14-day forecast horizon: **69**. Three of the 72 earlier matched fixtures had already passed kickoff and cannot receive a pre-match lock.
- Future ESPN-reconciled fixtures by league: Premier League 23; La Liga 15; Bundesliga 12; Serie A 16; Ligue 1 3.

## 2. Form-arm eligibility

Applying the V63 gates to completed same-league history only — minimum 10 prior matches for each team and each team's latest prior match no more than 14 days before kickoff — yields 29 candidate fixtures before the per-league result freshness check.

| League | Future reconciled fixtures | Pass 10-match + 14-day history gate |
|---|---:|---:|
| Premier League | 23 | 7 |
| La Liga | 15 | 6 |
| Bundesliga | 12 | 4 |
| Serie A | 16 | 9 |
| Ligue 1 | 3 | 3 |
| **Total** | **69** | **29** |

Premier League is excluded from the current candidate set because the latest persisted result row is dated 6 Dec, while fixtures on 12 Dec are still marked scheduled/unknown in the source file. The result feed therefore omits known intervening matchdays; this is not a valid current-form snapshot. After excluding Premier League, **22 fixtures** remain as Form-only research candidates: La Liga 6, Bundesliga 4, Serie A 9, Ligue 1 3.

## 3. Other model arms and inputs

- **xG:** 0 verified xG/xGA observations in the current 13 Dec normalized source snapshot. The 529-match canonical xG archive ends 21 Nov; the XGMind public snapshot captured 4 Dec is older than the V63 12-hour source-snapshot gate. No xG arm is eligible from this snapshot.
- **Harman50:** remains NULL because it requires both Form and xG. It is not approximated from Form alone.
- **Lineups / injury / suspension:** zero verified current pre-kickoff observations.
- **Bookmaker odds / movement:** zero verified timestamped observations. EV remains disabled.
- **Referee assignments:** no current verified assignment observations.

## 4. Lock decision

- 22 fixtures are Form-only research candidates subject to a fresh feature-branch source snapshot, a current-time recheck immediately before locking, immutable prediction payload/hash generation and the private canonical workbook hash.
- These 22 are **not locks**. No lock was created in this assessment.
- The required target of at least 100 genuine immutable pre-kickoff locks is not met. The current ESPN horizon exposes only 69 future fixtures and only 22 remain after conservative history/freshness gates.
- Do not backfill locks for the three fixtures already kicked off. Do not convert the 529 historical predictions, the 303 V26 replay rows or the 91-match holdout into prospective locks.
- The public main-branch snapshot is baseline evidence only; the V64 feature branch manual source workflow has not been dispatched. The latest source capture does not prove the branch's 21-day ESPN horizon fix has been live-validated.

## 5. Next operational sequence

1. Capture a fresh feature-branch source snapshot with the 21-day ESPN horizon and rerun exact fixture reconciliation.
2. Recheck per-league result freshness; keep Premier League excluded until Dec 12 results are present and reconciled.
3. For Form-only research locks, require the current 12-hour source freshness, exact source hashes, 10-match team history and 14-day latest-history gate.
4. Obtain a current PIT xG payload and approved usage terms before enabling xG or Harman50. No API key is embedded in code or chat.
5. Accumulate 100 unique future fixture locks across successive fresh snapshots; one fixture/model/version lock is immutable and cannot be recreated after kickoff.

**Status: LOCK READINESS PARTIAL — 22 Form-only candidates; 0 genuine locks; xG/Harman50/odds/lineup inputs UNKNOWN. Production HOLD.**