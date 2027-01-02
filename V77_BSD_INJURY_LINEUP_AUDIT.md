# V77 BSD Injury and Lineup Audit

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v77/bsd-independent-validation-20270102

## Existing V65 evidence

Confirmed-lineup status was reported available for 15/15 matches, predicted lineups 0, partial/missing 0. Unavailable-player records were non-empty for 0/15. These are not evidence that no players were injured.

## V77 status: UNKNOWN pending live test

The existing collector queries team squad availability and event lineups. It does not yet establish complete match-specific injury endpoint coverage.

Required distinctions:
- non-empty response with available/injured/doubtful/suspended/unknown players;
- empty list;
- field absent;
- endpoint error;
- confirmed lineup;
- predicted lineup.

Predicted lineups must never be treated as confirmed. Empty data must never be converted to no injuries.

Next implementation step: verify documented availability endpoint response schema and add a separately labelled endpoint probe without exposing raw player payloads.
