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

### StrikerAPI — bookmaker oranı ve hareketi için birincil düşük maliyetli aday
Mevcut collector ve kredi tavanı korunur. 500 kredi/ay ile tüm maçlarda yoğun line-movement taraması yapılmaz; önce maç başına tek odds snapshot, kritik maçlarda sınırlı hareket örneklemesi. Availability alanı sakatlık teşhisi sayılmaz.
- Secret: STRIKERAPI_API_KEY
- Ham yanıtlar public repoya yazılmaz.

### OpenFootAPI — ücretsiz planla yalnızca fixture/standings yedek adayı
Ücretsiz Starter 5.000 istek/ay fixtures, scores, standings, search sağlar. xG shot maps ve confirmed lineups Developer planında ($14/ay) listeleniyor. Ücretli plana geçmeden xG/kadro kaynağı olarak kullanılmayacak.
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
