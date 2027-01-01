# V71 Remediation Log
1. Created/continued isolated branch `v71/phase1-remaining-gaps-closure-20270102` from V70 base `0696347f00083396d79ff61c414d9bb2f650d4e6`.
2. Updated `.github/workflows/bsd-historical-shotmap-probe.yml`: missing secret fails closed; summary must exist; artifact missing is error; bounded sample raised to 60/12 per league.
3. Updated `.github/workflows/bsd-private-five-league-probe.yml` with same fail-closed protections.
4. Re-read Supabase with SELECT only: 504 locks; 504 timestamp checks; 75 explicit PIT timestamps; 75 team-ID pairs; XGMind 7,756 rows / 918 quarantined / 19 manifests.
5. Reviewed current BSD v4.0 license and provider events documentation. No written personal betting-use confirmation found.
6. No BSD workflow run, no provider API calls, no deduplication, no Supabase writes, no main writes, no PR merges, no paid API calls.
