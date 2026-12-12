# V51 — StrikerAPI beş lig örnekleme entegrasyonu

Tarih: 2026-12-12

## Sağlayıcı dokümanıyla doğrulanan uç noktalar
StrikerAPI REST uç noktaları POST /v1/{tool} biçimindedir. Ücretsiz plan aylık 500 kredi sunar.
- get_schedule: lig başına 2 kredi.
- get_data_status: 1 kredi; veri güncelliği ve bilinen boşluklar.
- get_team_stats: 5 kredi; takım başına maç başına xG/xGA ve şut ortalamaları. last=5 son beş maçı seçer. xG bazı lig/sezonlarda null olabilir; null asla sıfıra çevrilmez.
- get_odds: maç başına 5 kredi; sportsbook oranları snapshot.
- get_lineups: maç başına 5 kredi; ilk 11 ve yedekler. Endpoint yanıtı tek başına maç başlamadan önce confirmed XI garantisi değildir.
- get_line_movement: 10 kredi; yalnızca özel örnekleme, rutin probe içinde çağrılmaz.

Kaynak: https://strikerapi.com/docs

## V51 kod değişiklikleri
- `strikerapi_collector.py`: get_data_status için 1 kredi maliyeti tanımlandı; Premier League takımları için get_team_stats engeli kaldırıldı. Premier League slug'ı `soccer`, diğer dört lig kendi slug'larıyla kullanılır.
- `strikerapi_weekly_probe.py`: beş ligden ayrı ayrı gelecek fikstür ister; lig başına en erken gelecek maçı seçer; seçilen maçların iki takımında son beş maç xG/xGA, odds snapshot ve başlama zamanına 24 saatten az kaldığında lineups örneklemesi yapar. Her API çağrısı öncesinde kredi tavanı kontrol edilir.
- `.github/workflows/private-strikerapi-probe.yml`: yalnızca manuel çalışır. Secret yoksa API isteği yapmadan çıkar. Ham yanıtlar runner'ın geçici klasöründe tutulur ve iş bitiminde silinir; yalnızca sınırlı/sanitize edilmiş özet GitHub Step Summary'de gösterilir.
- `test_strikerapi_weekly_probe.py`: beş lig seçimi, xG alan kapsaması ve bütçe tavanı için mocked testler.
- `.github/workflows/python-regression-tests.yml`: StrikerAPI collector ve weekly probe regresyon testlerini çalıştırır.

## CI doğrulaması
- Python regression tests run #5: https://github.com/ufukblt/Futbol/actions/runs/48974959109 — SUCCESS.
- Source collector tests run #49: https://github.com/ufukblt/Futbol/actions/runs/48974910712 — SUCCESS.
- Mock testler sağlayıcıya gerçek istek atmaz. Gerçek coverage, endpoint erişimi ve xG boşlukları ancak secret ile manuel probe çalıştırılınca ölçülür.

## Kredi bütçesi
Varsayılan tek çalıştırma üst sınırı 110 kredidir. Yaklaşık plan:
- 5 lig schedule: 10 kredi
- data status: 1 kredi
- 10 benzersiz takım xG/xGA: 50 kredi
- 5 maç odds snapshot: 25 kredi
- Başlamasına 24 saatten az kalan maçlar için lineups: en fazla 25 kredi
Son çağrılar bütçeyi aşacaksa otomatik durur. Aylık 500 kredi sınırı için workflow'u sık çalıştırmayın; sağlayıcı panelinden kalan aylık krediyi kontrol edin. Bu, aylık bakiye üzerinde sağlayıcı tarafında hard lock değildir.

## Veri ve model güvenliği
- Bu probe bir coverage testidir; henüz normalized_data tablosuna veya tahmin motoruna veri yazmaz.
- Raw API payload'ları public repo, artifact veya commit içine konmaz.
- PitchAPI ve StrikerAPI xG alanları ayrı kaynak olarak tutulur; otomatik ortalama yoktur.
- Form, xG ve Harman yöntemsel olarak ayrı kalır.
- Odds timestamp ve bookmaker alanları görülmeden opening/closing sınıfı verilmez.
- Availability sakatlık feed'i değildir; absence -> injury eşlemesi yasaktır.
- 529 maçlık canonical workbook değiştirilmez.
- Prospective lock ve chronological calibration kabul kapıları tamamlanana kadar model HOLD kalır.

## Kullanıcı tarafında kalan tek aktivasyon
GitHub → Settings → Secrets and variables → Actions bölümüne `STRIKERAPI_API_KEY` ve PitchAPI denemesi için `PITCHAPI_API_KEY` ekleyin. Anahtarları sohbet veya repo dosyasına yazmayın. Sonra Actions → Private StrikerAPI weekly probe → Run workflow. Secret eklenmeden canlı sağlayıcı isteği yapılmaz.
