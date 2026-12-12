# V50 — Kaynak seçimi ve güvenli entegrasyon planı

Tarih: 2026-12-12

## Seçilen kaynaklar

### PitchAPI — xG ve kadro için birincil ücretsiz aday
Güncel sağlayıcı dokümanı ücretsiz planın 77 yarışma, 44 endpoint, şut bazlı xG/xGOT, kadro ve 15.000 istek/gün içerdiğini söylüyor. Sağlayıcının 29 Kasım 2026 tarihli şartları ticari kullanım, türev çalışma ve yeniden dağıtım için kendi koyduğu kısıt olmadığını belirtiyor; üçüncü taraf yarışma verisi üzerindeki hakları garanti etmiyor. Bu nedenle upstream hakları ve alan bazında coverage yine denetlenmeli.
- Plan: https://pitchapi.dev/free-football-api
- Şartlar: https://pitchapi.dev/terms
- OpenAPI: https://api.pitchapi.dev/openapi.json
- Mevcut collector: pitchapi_collector.py
- Secret: PITCHAPI_API_KEY

### StrikerAPI — odds birincil, xG çapraz kontrol ve kadro/availability adayı
Ücretsiz plan 500 kredi/ay. get_odds 5 kredi, date-wide odds 10 kredi; get_line_movement 10 kredi. Dokümanda get_team_stats endpoint'i maç başına takım xG/xGA ortalamaları ve son N maç filtresi sunuyor (5 kredi/çağrı); get_shot_map ise maç bazında şut koordinatları ve xG veriyor (10 kredi). get_lineups 5 kredi. Coverage lig/sezon bazında kısmi olabilir; get_data_status ile veri güncelliği ve known gaps önce kontrol edilmeli.
- Collector genişletildi: --include-data-status, --include-team-stats, --include-shot-map, --include-lineups, --include-movement, --include-availability seçenekleri. Önce get_data_status ile veri tazeliği/known gaps sorgulanabilir (1 kredi).
- Kredi tavanı aşılmadan xG son 5 maç takım/venue sorguları ve maç shot-map örneklemesi yapılabilir.
- Availability alanı sakatlık teşhisi sayılmaz. 500 kredi ile tüm liglerde her maça tüm uç noktaları çağırmak mümkün değil; maç seçimi ve bütçe zorunlu.
- Secret: STRIKERAPI_API_KEY
- Ham yanıtlar public repoya yazılmaz.

### OpenFootAPI — ücretsiz planla yalnızca fixture/standings yedek adayı
Ücretsiz Starter 5.000 istek/ay fixtures, scores, standings, search sağlar. xG shot maps ve starting XI Developer planında $14/ay olarak listeleniyor. Ücretli plana geçmeden xG/kadro kaynağı olarak kullanılmayacak.
- Docs: https://openfootapi.com/docs
- Pricing: https://openfootapi.com/pricing

### Football Charts — opsiyonel bağımsız benchmark
Ücretsiz plan fixtures, results ve model probabilities sağlar; xG ve closing market averages ücretli Personal planda. Ücretsiz kullanım kişisel/araştırma ve atıf şartlı; ücretli plan kullanıcı onayı olmadan alınmayacak. Ana tahmin modeli yerine geçmeyecek.

### Injury / probable XI — resmî kulüp ve lig kaynakları
Tamamen ücretsiz, lisansı açık ve beş ligde istikrarlı bir injury feed doğrulanmadı. Bu alanlarda kulüp/lig açıklamaları URL + yayın zamanı + yakalama zamanı ile manuel kanıt olarak tutulacak. Tahmini XI kaynakları kesin XI diye etiketlenmeyecek.

## Güvenli entegrasyon
- .github/workflows/private-provider-probe.yml yalnızca manuel tetiklenir.
- PitchAPI ham yanıtları geçici runner dizinine yazılır; özet dışında hiçbir dosya artefact/commit olarak yayımlanmaz ve iş sonunda silinir.
- Secret yoksa sağlayıcı isteği yapılmaz; anahtar loglanmaz.
- Probe, gerçek beş lig kapsamasını ve endpoint cevaplarını ölçer. Bu başarılı olmadan normalize/model girdisi üretilmez.
- StrikerAPI mevcut collector yalnızca private/local çalıştırılır; public raw payload saklanmaz.
- Form, xG ve Harman ayrıdır. Yeni kaynaklar önce challenger/backtest katmanında değerlendirilir.

## Açık kabul kapıları
1. Beş ligde en az 20 örnek maçta fixture ID ve home/away eşleşmesi doğrulaması.
2. xG coverage, lineup predicted/confirmed oranı, missingness ve freshness raporu.
3. İki kaynağın xG farkları maç bazında raporlanır; otomatik ortalama alınmaz.
4. Odds captured_at ve bookmaker alanı yoksa opening/closing diye etiketlenmez.
5. En az 100 immutable prospective lock ve chronological calibration testleri tamamlanmadan HOLD kalkmaz.
6. 529 maçlık canonical workbook değiştirilmez.

## Kullanıcıdan gereken dış adım
GitHub Settings → Secrets and variables → Actions:
- PITCHAPI_API_KEY
- STRIKERAPI_API_KEY

Anahtarları sohbet mesajına veya depoya koyma. Sonra Actions → Private provider probe → Run workflow ile iki günlük örnek tarih aralığını çalıştır. Bu ilk probe ücretsiz PitchAPI planının gerçek erişimini ölçer; ücretli OpenFootAPI/Football Charts planı başlatılmaz.


## V50.1 — StrikerAPI xG entegrasyonu
- StrikerAPI docs doğrulandı: get_team_stats 5 kredi; xg_for/xg_against, last N ve venue filtreleri mevcut. Metodoloji notu: sezon/filtre kapsamındaki maç başına ortalama; league and cup stages alike ifade edildiğinden lig bazlı kapsam doğrulanmadan doğrudan beş büyük lig maç xG'si olarak yorumlanmaz.
- get_shot_map 10 kredi; maç bazlı shot-level xG ve xg_point_in_time sağlar.
- Collector bu iki endpoint'i kredi tavanı altında isteğe bağlı çağıracak şekilde genişletildi.
- Team stats istekleri team, league, last, optional season parametrelerini kullanır; her iki takım ayrı çağrılır.
- Bu veri Form/xG/Harman ana motoruna henüz bağlanmaz. Önce kapsam, timestamp, exact match mapping ve xG discrepancy raporu üretilir.
- Dokümanlar: https://strikerapi.com/docs/get-team-stats ; https://strikerapi.com/docs/get-shot-map ; https://strikerapi.com/docs/get-data-status

- Competition mapping guard: `Premier League` is mapped to broad `soccer` for match-specific endpoints; `get_team_stats` is skipped for this league because the provider's enum has no dedicated Premier League value. No broad-soccer aggregates are mislabelled as EPL-only.
