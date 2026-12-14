# V130 — Canonical workbook byte and row-count re-verification
Audit date: 2026-12-14 UTC
Canonical workbook: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`

## File integrity
- Library entry: `/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`
- Bytes: 827,342
- SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`
- Current-session materialization to private working container succeeded.
- The locally materialized file hash matches the previously recorded canonical hash exactly.

## Workbook structural check
- Worksheet count: 74
- Canonical match sheet: `Mac_Duzeyi`
- Header row plus data rows: 530
- Match records: 529
- League distribution:
  - Premier League: 107
  - La Liga: 124
  - Bundesliga: 88
  - Serie A: 114
  - Ligue 1: 96
- Complete paired xG: 529/529
- Complete paired scores: 529/529

## Important distinction
This verifies the exact Library workbook bytes and canonical match-sheet structure in the current ChatGPT working environment. It does **not** prove that GitHub Actions can fetch the workbook from Supabase. The existing private `private-model-vault` bucket still requires the authorized upload, followed by runner-side fetch and SHA-256 equality check. No workbook bytes were placed in the public GitHub repository.

## Next gate
Upload this exact file to the existing private Supabase Storage bucket `private-model-vault` using the Supabase Dashboard. Then rerun the daily pipeline and verify the response header `x-model-sha256` equals the hash above. Only after that can the runner build new genuine pre-kickoff locks from the canonical workbook.

## Separate header-fixed QA copy (not canonical)
- Library file: `2026_27_Futbol_Model_Merkezi_v11_HEADER_FIXED_QA_COPY.xlsx`
- Bytes: 828,583; SHA-256: `18352679d84cce4bca0099cae629bf4728031263cf07c7c717cc07fc008ac0f3`.
- It contains 75 sheets, including an added `QA_Denetim_Notu` sheet.
- Its `Mac_Duzeyi` sheet is byte-value identical at the cell-value level to the canonical workbook: 530 rows including header (529 match rows), with the same 529/529 paired xG and 529/529 paired scores.
- The QA note states that only `Zaman_Duyarli_Tahminler` H1:L1 headers were reordered/corrected, with no data, coefficient, prediction, score or formula values changed; it also reports 303/303 standard and 303/303 120-game 1X2 Poisson checks.
- The QA file explicitly labels itself a non-canonical copy. Keep the original 827,342-byte workbook as the canonical runner input unless a formal version promotion is separately audited and recorded.
