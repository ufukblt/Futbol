# V54 — Entegrasyon, kanıt ve regresyon durumu

Tarih: 2026-12-12

## Doğrulanmış tamamlanmalar
- Keyless Open-Matchday + ESPN günlük fikstür/sonuç toplama ve normalize veri hattı V47'den beri mevcut; son bilinen başarılı veri akışı 1,752 fixture, 11,126 observation, 0 orphan, 0 invalid timestamp idi.
- PitchAPI OpenAPI sözleşmesi ve response-shape guard eklendi.
- StrikerAPI beş lig probe'u; data status + beş lig schedule, en yakın maç seçimi, home/away venue-aware last-5 xG/xGA örneklemesi, odds snapshot ve kickoff'a 24 saatten az kalmışsa lineup sorgusu yapacak şekilde hazırlandı.
- StrikerAPI probe minimum 11 kredi kontrolü yapar; varsayılan 110 kredi üst sınırı vardır. Ücretsiz planın aylık 500 kredi sınırı aşılmamalı.
- Ham provider payload'ları public repo veya public Actions artifact'ine yazılmaz; probe temp klasörünü siler ve yalnızca sanitize edilmiş summary gösterir.
- Fixture adapter exact-only ve duplicate-key rejection ile güçlendirildi.
- Forecast locker; created/cutoff/kickoff zamanlarını, hash bütünlüğünü, append-only ID'yi ve ayrı form/xg/harman50 model anahtarlarını doğrular.
- Availability evidence validator; injury/suspension/availability/lineup iddialarını kaynak URL ve UTC timestamp ile doğrular. Tahmin edilen ve doğrulanmış kadro ayrı kalır. Model ingestion kapalıdır.
- README ve source runbook güncellendi; runbook eski CSV doğrulama komutundan JSONL validator'a düzeltildi.

## Test kanıtı
- GitHub Actions Python regression run #37: SUCCESS; 46 tests, OK.
- https://github.com/ufukblt/Futbol/actions/runs/48976299273
- Testler provider collectors, StrikerAPI budget/venue probe, forecast locker, fixture adapter, offline model, aliases, research validation ve availability evidence alanlarını kapsar.

## Gerçek sağlayıcı verisi — henüz doğrulanmadı
- PITCHAPI_API_KEY ve STRIKERAPI_API_KEY repository secrets olarak mevcut değil/erişimimizde değil; canlı probe çalıştırılmadı.
- Bu yüzden gerçek xG/lineup/odds coverage, gerçek provider response schema, match ID crosswalk ve source freshness teyit edilmiş sayılmaz.
- Sağlayıcı saklama/retention/redistribution şartları public depoda ham veya oyuncu seviyesinde türetilmiş veri tutmayı henüz destekleyecek şekilde onaylanmadı. Bu nedenle raw payload'lar public repo'da tutulmuyor.
- Sakatlık/ceza kanıt validator'ı hazır; ancak beş lig için gerçek ve kaynaklandırılmış oyuncu kanıtı henüz girilmedi.
- PitchAPI ve StrikerAPI'nin private workflow'ları manuel dispatch gerektirir. Bu oturumdaki GitHub bağlantısı workflow_dispatch çağrısı sunmadığı için workflow'ları buradan tetikleyemedim.

## Model ve veri koruma kararı
- Canonical workbook: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`, 529 maç; değiştirilmedi.
- Form, xG ve Harman50 metodolojik olarak ayrı tutulur.
- Standart yeniden değerlenebilen xG, point-in-time alanı olmadan tarihsel backtest'e alınmaz.
- Eksik veri null/unknown kalır; kadro yokluğu sakatlık sayılmaz.
- 100+ prospective immutable pre-match lock, gerçek veri kapsamı ve kronolojik kalibrasyon tamamlanmadan model HOLD / RESEARCH ONLY.
- Bu rapor hiçbir modelin bahis/üretim kullanımına hazır olduğunu iddia etmez.

## Hesap sahibi tarafında kalan son adımlar
1. GitHub Settings → Secrets and variables → Actions içine `PITCHAPI_API_KEY` ve `STRIKERAPI_API_KEY` ekle; anahtarları sohbet veya commit içine yazma.
2. GitHub Actions içinden `Private provider probe` için UTC tarih aralığı seçerek PitchAPI workflow'unu, `Private StrikerAPI weekly probe` için 7 gün ve 110 kredi ile StrikerAPI workflow'unu manuel çalıştır.
3. Sanitize edilmiş Step Summary çıktılarını incele. Ham yanıtları ancak sağlayıcı koşulları ve özel saklama alanı onaylandıktan sonra normalize staging'e al.
4. Gerçek coverage, missingness, freshness ve exact fixture crosswalk raporları geçmeden model girişini açma.

Son karar: Yazılım ve mocked-regression katmanı tamamlandı; gerçek provider bağlantısı, lisans/özel saklama ve prospective evidence kullanıcı hesabı erişimi gerektirdiğinden dış bağımlılık aşamasında bekliyor.

## V55 — StrikerAPI şema ve kredi görünürlüğü
- Weekly probe artık `data.games` ve `data.teams` alanlarını şema açısından doğrular. Beklenmeyen veya boş yanıt, sessizce sıfır fikstür ya da xG yokluğu sayılmaz; `data_shape_errors` içine yazılır.
- Kredi yetmediği için atlanan istekler `budget_skips` listesine eklenir; endpoint, kimlik, gereken kredi ve kalan kredi gösterilir.
- Özel workflow Step Summary artık şema hatalarını ve kredi nedeniyle atlanan çağrıları da gösterir.
- Yeni testler: bozuk team stats şeması, bozuk schedule şeması ve kredi nedeniyle lineup isteğinin atlanmasının raporlanması.
- GitHub Actions run #46: SUCCESS; 49 test, OK.
- Run: https://github.com/ufukblt/Futbol/actions/runs/48976515373


- Final confirmation after documentation/workflow updates: GitHub Actions run #48 SUCCESS; full suite passed again.
- https://github.com/ufukblt/Futbol/actions/runs/48976552943


## V56 — Sağlayıcı kullanım sınırı ve kimlik doğrulama
- StrikerAPI `get_team_stats` yanıtında `teams[].team_id` alanı ile istenen takımın kimliği birebir eşleşmeden xG kabul edilmez. Yanlış takım satırı coverage sayılmaz; şema hatası olarak raporlanır.
- xG alanları yalnızca numeric veya null olabilir. Null değer gerçek eksik veri olarak kalır; sıfıra çevrilmez.
- Bu doğrulama StrikerAPI dokümantasyonundaki `team_id`, `xg_for`, `xg_against`, `games` alanlarına göre kuruldu.
- PitchAPI kendi dokümantasyonunda hizmetin broadcast/betting integration için lisanslı feed olmadığını belirtiyor. Bu nedenle PitchAPI verisi üretim/bahis entegrasyonuna bağlanmayacak; yalnızca şartları izin verdiği ölçüde araştırma/karşılaştırma için değerlendirilecek. Üretim kararı için kullanım hakkı ayrıca yazılı doğrulanmalı.
- StrikerAPI team stats metodunun tüm final maçları (lig ve kupa dahil) kapsayabildiği için competition scope ve venue filtreleri açıkça raporlanmalı.


- V56 final regression: GitHub Actions run #53 SUCCESS; 51 tests, OK. Includes exact StrikerAPI team_id mapping and null xG preservation.
- https://github.com/ufukblt/Futbol/actions/runs/48976739932


## V57 — StrikerAPI xG model handoff
- Private StrikerAPI probe emits a sanitized `model_inputs.json`: validated team-level last-five xG/xGA, exact team ID/name, venue, games, retrieval timestamp and raw snapshot SHA-256. It is not match-level xG.
- Private workflow publishes this input as a short-lived 3-day Actions artifact; raw provider responses remain temporary and are deleted.
- Offline engine accepts `--provider-team-strength`. Provider xG requires exact league/team-name/home-away venue mapping, both teams available, numeric xG/xGA, at least 3 games, and snapshots no older than 168 hours.
- If provider input is supplied but either team is unmapped/stale, xG remains unavailable; no silent fallback to workbook xG. Form remains separate; Harman50 requires both Form and xG.
- Source snapshot hashes and timestamps are retained. Canonical workbook remains read-only.
- Regression run #65 SUCCESS: 55 tests, OK. https://github.com/ufukblt/Futbol/actions/runs/48977013159
- Live credentials and real data remain unverified; this is a tested integration path, not a claim that live data has entered forecasts.


## V58 — Nokta-zamanı ve lig kapsamı güvenlik denetimi
- İncelemede provider xG'nin önceki uygulamasında tahmin anı yerine çalışma anı kullanılarak geçmiş tarihli fikstürlere daha yeni sağlayıcı verisinin girebilmesi riski bulundu. Motor artık fixture CSV'de timezone-aware `input_cutoff_utc` ve `kickoff_utc` olmadan sağlayıcı xG kabul etmiyor; cutoff kickoff'tan önce olmalı ve iki takımın snapshot'ı cutoff anında mevcut olmalı.
- StrikerAPI team-level aggregate'larının lig + kupa maçlarını içerebilme riski nedeniyle probe girdisi `competition_scope=league_and_cup_unfiltered` olarak işaretleniyor. Motor yalnızca `league_only` kapsamını kabul ediyor; mevcut probe çıktısı bu nedenle xG katmanına alınmıyor.
- Sağlayıcı dosyası verilmiş fakat kapsam/eşleşme/tazelik nedeniyle reddedilmişse geçmiş workbook xG'sine sessiz fallback engellendi; xG o maç için unavailable kalır.
- Negatif xG, geçersiz SHA-256, team_id eksikliği ve yetersiz maç sayısı kabul edilmiyor.
- README'de yeni cutoff ve scope koşulları belgelendi.
- GitHub Actions run #76 SUCCESS: 58 tests, OK. https://github.com/ufukblt/Futbol/actions/runs/48977433109
- Sonuç: kod güvenlik testleri geçti. Ancak StrikerAPI'nin league-only veri sağlayabildiği henüz kanıtlanmadı; gerçek API bağlantısı ve lisans doğrulaması hâlâ bekliyor. Bu nedenle canlı provider xG model girişi bilinçli olarak kapalıdır.
