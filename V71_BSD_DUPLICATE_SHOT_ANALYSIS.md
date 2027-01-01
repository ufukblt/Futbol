# V71 BSD Duplicate Shot Analysis
## Provider documentation evidence
BSD's football events documentation says upstream shot feeds can repeat rows with the same side, minute and player but different xG or situation. It recommends dropping repeated side/minute/player rows only when a clean shot count is needed. It does not establish that such rows are duplicate snapshots or safe to remove from xG totals.

## Interpretation
- `(home/away, minute, player_id)` is a collision-prone composite key, not a unique shot/event ID.
- The same player can take more than one shot in a minute; distinct shots may collide on this key.
- A different xG or `sit` value is evidence against blindly treating rows as identical.
- Match-level and shot-level totals may diverge because the provider aggregates different upstream feeds and refreshes them on different schedules.
- The minute series can track the shotmap closely without proving either feed is correct.

## V71 action
No deduplication applied. No current raw BSD sample was retrieved in this V71 run; no current sample-level counts or causes can be asserted. Keep duplicate-key rows intact; quarantine affected matches for aggregate comparisons until a run artifact contains event IDs/shot IDs and raw rows.
