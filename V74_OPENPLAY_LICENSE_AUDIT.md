# V74 OpenPlay License Audit
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: RIGHTS_UNVERIFIED — production use BLOCKED pending upstream-rights evidence

## Reviewed evidence
- Candidate repository: https://github.com/lmmaster/openplay
- Repository metadata identifies the default branch as `main`; its visible tree contains only `.gitignore`, `DATA_DICTIONARY.md`, `LICENSE`, and `README.md`. No data Parquet files or pipeline source are in that repository tree.
- README states that data files are separate downloads in a GitHub release and links to https://github.com/nlbair/openplay/releases. The linked repository/release endpoint could not be retrieved through the connected GitHub source during this audit; downloadable release assets and their bytes therefore remain UNVERIFIED.
- LICENSE text declares CC BY 4.0 for files attached to releases and permits reuse/adaptation, including commercial use, with attribution to “openplay (Noah Bair)”.
- The same LICENSE explicitly says underlying match event data was collected from public match pages on WhoScored.com, showing data from the Opta feed (Stats Perform), and says OpenPlay is not affiliated with or endorsed by them.

## Rights analysis
The OpenPlay repository's CC BY 4.0 declaration is evidence of the repository author's stated license for the release. It is not proof that the author has authority to sublicense every underlying WhoScored/Opta event field for all downstream uses. No upstream permission, data-provider license, written authorization, or rights-holder statement was found in the reviewed repository files.

| Use | Evidence | Status |
|---|---|---|
| Free download | README describes a free snapshot and GitHub release files | PARTIALLY_VERIFIED; actual release assets not retrieved |
| Private storage | CC BY 4.0 text permits sharing/adaptation, subject to rights scope | RIGHTS_UNVERIFIED upstream |
| Private model training | CC BY 4.0 text broadly permits adaptation | RIGHTS_UNVERIFIED upstream |
| Betting prediction model | No explicit upstream permission or prohibition established | RIGHTS_UNVERIFIED |
| Commercial use | Repository license says commercial reuse is permitted | RIGHTS_UNVERIFIED upstream |
| Raw redistribution | Repository license says sharing permitted, subject to underlying rights | RIGHTS_UNVERIFIED upstream |
| Attribution | Explicit attribution required by stated CC BY 4.0 license | VERIFIED as repository license condition |

## Decision
Do not mark OpenPlay rights as cleared. Set source status to `RIGHTS_UNVERIFIED`; keep it out of production and all betting-model training until upstream rights are documented or written permission is obtained. Do not copy or redistribute raw release payloads during this hold.

## Required evidence to clear
1. Identify the actual release repository and obtain the exact release/tag and asset URLs.
2. Obtain a written statement from the maintainer identifying upstream data rights and authority to license the event fields.
3. Obtain applicable WhoScored/Stats Perform terms or written authorization that covers private storage, model training, betting prediction use, and commercial use if relevant.
4. Record attribution and redistribution obligations per asset.
