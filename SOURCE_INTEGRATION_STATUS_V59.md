# V59 — Kanonik workbook denetimi ve veri kapsamı düzeltmesi

Tarih: 2026-12-12

## 1. Kanonik workbook doğrudan incelendi
Library'deki `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` dosyası salt okunur biçimde incelendi; dosya değiştirilmedi.

- `Mac_Duzeyi`: 529 maç, 14 kolon; maç düzeyinde gol, xG, şut ve isabetli şut alanları.
- `Takim_Adi_Denetimi`: lig kapsamlı takım adı eşleştirmeleri.
- `API_Fikstur`, `API_Sakatliklar`, `API_Oranlar`, `API_Ilk11`: yalnızca başlık satırı var; gerçek API kayıtları henüz yok.
- `xG_Kaynak_Kapsam`: xGTables v1 CSV / Sportmonks kaynak etiketli; mevcut dosyada beş ligde toplam 529 maçın iki taraf xG alanı dolu.
  - Premier League 107/107
  - La Liga 124/124
  - Serie A 114/114
  - Bundesliga 88/88
  - Ligue 1 96/96
- Bu 529 kayıt tarihsel çalışma dönemini kapsar; 12 Aralık 2026 güncel veri akışı olarak yorumlanamaz.

## 2. Workbook içinde bulunan, fakat repository motoruna henüz taşınmamış araştırma adayları

### Venue-aware Poisson xG
Workbook notları, ev ve deplasman xG/xGA geçmişini ayrı kullanır; takım oranlarını dört maçlık lig önseliyle küçültür. 529 maçın tamamında tahmin tablosu, en az iki önceki iç saha ve iki önceki deplasman maçı bulunan 303 maçta performans ölçümü vardır.

- 303 maç: log loss 0.9982, Brier 0.5959, 1X2 doğruluğu %51.49, tam skor %12.21.
- Aynı örneklemde lig geçmişi sonuç oranı referansı: log loss 1.0657, Brier 0.6451, 1X2 doğruluğu %45.87.
- Workbook'un kendi kararı: ileriye dönük kilitli test olmadan üretim varsayılanı yapılmamalı.

### Ridge takım-gücü Poisson
Ayrı bir aday; reg=2, eğitimde seçilen sıcaklık T=0.91 ile 91 maçlık kronolojik kontrol bölümünde:
- Kalibre log loss 0.89504; referans 0.95086.
- Kalibre Brier 0.52257; referans 0.56207.
- 1X2 doğruluğu %62.64; referans %60.44.
- 91 maçlık kontrol dönemi kısa; beş lig bazında örneklem küçüktür. Üretime alınmıyor.

Repository `offline_model_engine.py` mevcut durumda üç çekirdek hattı all-venue son beş maç üzerinden çalıştırıyor. Bu nedenle workbook'taki venue-aware ve ridge takım-gücü adaylarının aynısı değildir. Mevcut üçlüye dokunulmadı; adayların ayrı bir research modülünde workbook sonuçlarına birebir parity testi olmadan entegre edilmesi doğru olmaz.

## 3. Veri kalitesi raporunda bulunan kapsam hatası ve düzeltme

Önceki normalize raporda maç istatistiklerinin paydası tüm fikstürleri, yani henüz oynanmamış maçları da kapsayabiliyordu. Bu, tamamlanmış maç istatistiklerinin kapsama yüzdesini olduğundan düşük gösterirdi.

V59 düzeltmesi:
- Normalize fixture satırına `is_completed=true/false` eklendi.
- Open-Matchday tamamlanmış maç istatistiklerinin beklenen alan matrisi artık yalnızca `is_completed=true` maçları paydaya alıyor.
- Fikstür alanı tüm fikstürleri, ESPN reconciliation alanları ise yalnızca reconciliation-eligible fikstürleri payda olarak kullanmaya devam ediyor.
- `test_source_quality_report.py` içine tamamlanmış maç paydası testi eklendi.
- `test_adapt_source_snapshots.py` içine tamamlanmışlık bayrağı testi eklendi.

Bu düzeltme veri kalitesini daha doğru ölçer; kaynağın gerçek doğruluğunu veya lisansını tek başına kanıtlamaz.

## 4. Kaynak hakkı ve teknik yol

### StrikerAPI
12 Aralık 2026 tarihli resmi dokümantasyon:
- Free: 500 kredi/ay.
- `list_games` 2 kredi; `stage=league` seçeneği var.
- `get_events` 10 kredi; shot olaylarında `xg_point_in_time` alanı var ve önceki sezonlarda eğitilmiş model tanımıyla tarihsel backtest için kullanılabiliyor.
- Kendi modelinde kullanma, araştırma, backtest ve hesap açıkken saklama izni var; ham veri seti/feed/API olarak yeniden dağıtım yasak.
- `get_team_stats` toplulaştırılmış ortalamaları lig ve kupa aşamalarını birlikte içerebilir. Bu yüzden mevcut weekly probe'un aggregate girdisi lig-only diye etiketlenemez ve model tarafından reddedilmeye devam eder.

Sonraki teknik araştırma adımı: `list_games(stage=league)` ile lig aşaması maçlarını exact ID ile almak; gerekli seçilmiş maçlarda `get_events(kind=shots)` üzerinden takım bazında `xg_point_in_time` toplamak. Bu yöntem doğru PIT ve lig aşaması semantiği sağlar; ancak her maç için 10 kredi olduğundan 500 kredi/ay ücretsiz limit tüm beş ligde her maç için kapsam sağlamaz. Bu nedenle kredi bütçesi ve öncelikli maç kapsamı açıkça raporlanmalı; veri yoksa tahmin katmanı null kalmalı.

### PitchAPI
Resmi fiyatlandırma sayfası ücretsiz plan ve shot-level xG tanımlıyor; ancak ürün sayfası hizmetin betting integration için lisanslı feed olmadığını açıkça belirtiyor. Resmi terms sayfasındaki geniş kullanım izni ile betting-feed uyarısı arasında amaç özelinde teyit gerektiren bir ayrım var. Bu nedenle bahis odaklı üretim tahminlerine bağlanmıyor.

### Open-Matchday
Resmi README, kullanımını informational/non-commercial olarak tanımlıyor; kişisel proje ve araştırma atıfla mümkün, ticari veri feed'i olarak satış/alt lisans yasak. Bu kaynak fikstür/sonuç katmanında kalır; xG, kadro, sakatlık veya oran kaynağı değildir.

## 5. Mevcut release kararı
- Kod regresyonu: son tamamlanan test koşuları ayrı ayrı doğrulanır; V59 coverage fix için CI sonuçları bekleniyor.
- Canlı API: anahtarlar ve gerçek yanıtlar doğrulanmamış.
- Tahmin modeli: HOLD / RESEARCH ONLY.
- Workbook: değişmedi.
- Form, xG, Harman50 ayrımı: korundu.
- Tahmin kilidi: üç model alanı mevcut; kullanılamayan model null olarak kalır.
- 100+ gerçek, ileriye dönük ve değişmez maç kilidi olmadan üretim/bahis güvenilirliği iddia edilmez.


## 6. V59 uygulama ve son çalışma kanıtı

- Adapter/coverage fix commit: `6d4242f6786936b7d3e2c018120839c1002fa32b`.
- Source collector tests: SUCCESS, run #48978207650.
- Python regression tests: SUCCESS, run #48978207639.
- Daily five-league snapshot: SUCCESS, run #48978207653.
- Follow-up Python regression after report documentation: SUCCESS, run #48978241298.
- Final Python regression after README link: SUCCESS, run #48978251141.

Latest daily snapshot (12 Dec 2026 13:11 UTC):
- 1,752 fixtures across five leagues; 11,126 observations.
- 0 orphan observation rows; 0 invalid/missing observation timestamps.
- ESPN exact reconciliation: 90 eligible matches reconciled; 1,662 fixtures outside reconciliation window (not classified as unmatched).
- Completed-match home-shot coverage, now measured against completed matches only:
  - Premier League: 140/140 (100.00%)
  - La Liga: 151/153 (98.69%)
  - Bundesliga: 108/109 (99.08%)
  - Serie A: 140/141 (99.29%)
  - Ligue 1: 117/118 (99.15%)
- These are Open-Matchday completed-match statistics, not xG. Provider xG, lineup, injuries and odds remain at zero observed coverage in the current normalized layer.
- Canonical workbook is not installed under repository `data/`; daily forecast-lock step correctly skipped. No live model forecasts were fabricated or locked.

## 7. V60 — League-only point-in-time xG collector

A new separate collector, `strikerapi_pit_xg_collector.py`, was added rather than relaxing the existing scope guard on `get_team_stats`.

- Accepts only exact `stage=league` match rows with provider game IDs, league, UTC kickoff, team names and exact team IDs.
- Calls StrikerAPI `get_events(kind=shots)` and sums only `shot.xg_point_in_time`; current/revalued `shot.xg` is ignored.
- Requires valid event schema; null PIT values remain missing, not zero.
- Builds venue-specific team xG/xGA means from up to the last five supplied league-only matches; minimum three complete matches.
- Outputs exact team IDs, observed timestamps, source SHA-256 references and `competition_scope=league_only` for the existing offline model input schema.
- Raw API payloads are not written; only sanitized match/team aggregates are saved.
- Credit cost: 10 per match; hard per-run budget 10–125. The 500-credit monthly free plan makes this a selective high-priority sample, not full five-league full-fixture coverage.
- The collector does not discover games by itself; input must be built from exact `list_games(stage=league)` results. No fuzzy ID matching.

Validation:
- Python regression run #48978380463: SUCCESS, 63 tests, including five new PIT xG collector tests.
- Run URL: https://github.com/ufukblt/Futbol/actions/runs/48978380463
- Source-only test run #48978365944: SUCCESS.
- Live API credentials/data still not available in this session; this proves mocked code behavior, not live provider coverage.
- Runbook updated with the exact CSV schema and command. Production model remains HOLD until a real private run produces eligible inputs and prospective locks.

## 8. Public repository data-exposure safeguard

The repository is public. Review found that the earlier StrikerAPI workflow uploaded `model_inputs.json` as a GitHub Actions artifact and included per-team xG values in its run summary. Although raw provider payloads were deleted, derived team xG values should not be exposed as a public dataset/artifact under the provider's no-redistribution rule.

Corrective changes:
- Removed the public Actions artifact upload from `.github/workflows/private-strikerapi-probe.yml`.
- Removed per-team xG values from the public Step Summary allowlist; only coverage booleans and non-value metadata remain.
- Workflow now deletes both raw responses and derived model inputs from the runner.
- `README_OFFLINE_MODEL.md` now instructs private/local generation of `model_inputs.json`; it no longer tells users to download a public artifact.
- The V60 PIT xG collector writes only a sanitized local output and does not persist raw provider responses.

This safeguard prevents accidental public redistribution. It also means the public workflow cannot hand the model input back as an artifact. A live model run must occur in a private/local environment or a private repository with provider-compliant storage. No live provider request was made in this session.

## 9. V61 — Exact historical league fixture crosswalk

Added `strikerapi_pit_game_crosswalk.py` to close the remaining game-ID preparation gap before the PIT xG collector:
- Takes target fixtures `date,league,home_team,away_team`.
- Calls `list_games` once per target league with `stage=league` and `status=final`.
- Selects the target home club's recent home matches and target away club's recent away matches.
- Uses exact normalized team names only; no fuzzy aliases or guessed IDs.
- Deduplicates game IDs and outputs `pit_games.csv` with exact provider team IDs and UTC kickoff values for the PIT xG collector.
- One target fixture in each of five leagues, last four home/away games, is expected to need up to 10 credits for the five league queries plus up to 400 credits for 40 unique match-event requests. Actual count is determined by exact matches, shared history and provider coverage.
- Tests cover exact venue history and a name mismatch without promoting it to an alias.

Validation:
- Python regression run #48978676740: SUCCESS, 65 tests, OK.
- https://github.com/ufukblt/Futbol/actions/runs/48978676740
- Still mocked tests only; no provider key or real API response has been verified.

## 10. V62 — Strict historical cutoff in PIT game crosswalk

A chronology review found that the PIT game crosswalk selected each team's latest final matches without first excluding matches on or after the target fixture date. That could introduce same-day/future leakage when building historical inputs for a target slate.

Correction:
- The crosswalk now parses each provider kickoff as a timezone-aware timestamp.
- Only matches whose UTC calendar date is strictly earlier than the target fixture date are eligible.
- Same-day, future, malformed and timezone-naive kickoff records are excluded from team-history selection.
- The selection is filtered before sorting and applying the requested last-N venue window, so excluded rows cannot crowd out valid earlier matches.
- A regression fixture includes same-day and future matches and verifies that neither enters pit_games.csv.
- The PIT collector output is also passed through the actual offline model loader in regression tests, checking the emitted schema/team IDs are accepted by the model's provider input reader.

Validation:
- Chronology fix commit: 2be30458c811fc56ed9478f49544b95ef2bdf3f9.
- Latest regression run: #48979195566, SUCCESS; 65 tests.
- Run URL: https://github.com/ufukblt/Futbol/actions/runs/48979195566
- This validates mocked/local behavior only. It does not establish live StrikerAPI coverage or forecast quality.
