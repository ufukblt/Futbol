# V64 Canonical Data Dictionary

## Provenance contract
Every observation must carry source ID, source record ID, snapshot ID, captured UTC timestamp, event/published UTC timestamp where available, data status, license status and validation status. A raw value without provenance is not eligible for modeling.

## Status vocabulary
- VERIFIED: exact source record and validation checks passed.
- UNVERIFIED: value exists but identity/authority is not established.
- MISSING: expected value absent from source.
- UNKNOWN: no reliable determination is available.
- NOT_AVAILABLE: provider does not expose this field.
- CONFLICT: two eligible sources disagree.

## Match identity
Canonical match key is league + season + kickoff UTC + canonical home team ID + canonical away team ID. Source event IDs remain source-specific and are never substituted for canonical IDs.

## Numeric fields
All missing numeric fields are SQL NULL. Do not coerce NULL to zero or league mean. Score values must be non-negative integers. Decimal odds must be >1. xG values must be non-negative and retain provider identity.

## Temporal eligibility
For pre-match model features: event time and publication/capture time must both be no later than the prediction cutoff; the cutoff must be earlier than kickoff. Late corrections are retained as later observations and cannot mutate prior prediction locks.

## Model separation
FORM, XG and HARMAN outputs are stored separately. A missing xG input does not create a zero xG feature; the xG and Harman tracks remain unavailable while the Form track may remain eligible.
