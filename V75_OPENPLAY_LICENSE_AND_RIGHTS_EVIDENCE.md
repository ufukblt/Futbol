# V75 OpenPlay License and Rights Evidence
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: RIGHTS_UNVERIFIED — production and model training blocked

| Rights category | Evidence | Status | Required action |
|---|---|---|---|
| Package code use | openplay-py LICENSE declares MIT for code | VERIFIED for code only | Preserve code attribution/license |
| Dataset license claim | lmmaster/openplay LICENSE states CC BY 4.0 for release files | PARTIALLY_VERIFIED | Confirm exact release and applicable license |
| Upstream data authority | LICENSE says underlying events collected from WhoScored pages showing Opta/Stats Perform feed | RIGHTS_UNVERIFIED | Obtain rights-holder/maintainer authority evidence |
| Download | README/client describe public download, but data repository/release returns 404 | PARTIALLY_VERIFIED | Obtain working asset URL |
| Private storage | CC BY 4.0 statement, upstream rights unresolved | RIGHTS_UNVERIFIED | Written upstream permission |
| Internal analysis | No upstream rights evidence located | RIGHTS_UNVERIFIED | Written clarification |
| ML training | No upstream rights evidence located | RIGHTS_UNVERIFIED | Explicit permission |
| Betting prediction use | No explicit permission located | RIGHTS_UNVERIFIED | Explicit permission covering wagering/prediction use |
| Commercial use | CC BY 4.0 statement at repository level only | RIGHTS_UNVERIFIED | Confirm upstream rights and commercial scope |
| Raw redistribution | CC BY 4.0 statement at repository level only | RIGHTS_UNVERIFIED | Confirm rights to sublicense upstream fields |
| Derived data redistribution | No specific evidence | UNKNOWN | Clarify derivative-data obligations |

## Important distinction
The openplay-py repository has an MIT code license. That license covers the Python package code, not the football data. The lmmaster/openplay repository's data license statement does not independently prove authority to sublicense the upstream WhoScored/Opta event feed.

No legal opinion is expressed here. Until written evidence resolves upstream rights, keep OpenPlay out of production, betting-model use and training.

## Clarification request — prepared, not sent
Please confirm:
1. Whether nlbair/openplay is the intended public data repository and whether data-v0.1.0 is still published.
2. The exact public release/tag and asset URLs, including checksums.json.
3. The legal basis on which the underlying WhoScored/Opta event fields are distributed under CC BY 4.0.
4. Whether private storage, internal analysis, ML training, betting prediction models, commercial use and redistribution of raw/derived data are permitted.
5. Any attribution, retention or redistribution conditions.
