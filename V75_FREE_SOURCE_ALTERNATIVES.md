# V75 Free Source Alternatives
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: INITIAL TRIAGE — no new source approved for production

| Candidate | Documented strength | Limitation / rights gate | V75 decision |
|---|---|---|---|
| Open-Matchday | Public README advertises 2026/27, five leagues, CSV fixtures/results and match statistics | Must independently inspect exact files, timestamps, xG fields and license; refreshed dataset does not itself prove pre-kickoff snapshots | Investigate separately; no production approval |
| StatsBomb Open Data | Public event JSON, selected competitions/seasons, lineups and event data | Provider describes research/genuine-interest use; commercial/betting use not cleared; not complete current five-league feed | Research-only candidate subject to exact terms |
| OpenFootball football.json | CC0 fixtures/results for all five leagues and more | No xG or rich event data; verify current-season freshness and actual coverage | Candidate for fixture/result cross-check only |
| 11footy | Broad historical events/shots/xG according to its repository | CC BY-NC 4.0; non-commercial restriction conflicts with commercial betting project use | Keep excluded from commercial/betting pipeline |
| Wyscout open research dataset | Historical event dataset and research publication | Limited historical scope; confirm exact data license and downstream intended use | Research candidate only |
| OpenPlay | Rich event and shot/xG schema | Data release inaccessible; upstream rights, raw integrity and PIT unresolved | Research candidate — not approved |

## Priority
1. Open-Matchday: inspect current files and data dictionary; do not infer PIT from daily refresh.
2. OpenFootball: consider only for fixture/result cross-checking, keeping it separate from xG.
3. StatsBomb: preserve research-only restrictions and do not use commercially without explicit permission.
4. Continue looking for rights-cleared pre-match injury/lineup sources.

No source is promoted merely because it is free to download.
