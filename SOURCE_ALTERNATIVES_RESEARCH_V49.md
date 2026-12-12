# V49 — Alternatif Futbol Veri Kaynakları Araştırması

Tarih: 2026-12-12
Durum: Araştırma / kaynak adayları; canlı entegrasyon ve model kabulü değildir.

## Karar özeti

Tek sağlayıcıya bağımlı kalınmayacak. Kaynaklar alan bazında yedekli kullanılacak; her gözlemde kaynak, maç kimliği, yakalama zamanı, veri zamanı, lisans/erişim durumu ve doğrulama seviyesi korunacak. Kaynaklar arası anlaşmazlıklar sessizce birleştirilmeyecek.

## Kaynak karşılaştırması

| Kaynak | Fikstür/sonuç | xG | Kadro | Sakatlık/ceza | Oran | Ücretsiz erişim | Karar |
|---|---|---|---|---|---|---|---|
| PitchAPI | Var | Şut bazlı xG/xGOT | Var; predicted/confirmed ayrımı kontrol edilmeli | Belgelenmiş kapsam net değil | Yok | 15.000 istek/gün; güncel + önceki sezon | xG/kadro için ilk teknik aday. Sağlayıcı bahis/broadcast lisanslı feed olmadığını söylüyor; kullanım hakkı teyidi şart. |
| OpenFootAPI | Var | FotMob/Understat shot map mevcutsa | Onaylı ilk 11 | Açıkça doğrulanmış injury feed görünmüyor | Fair-odds benchmark | Starter 5.000 istek/ay; gelişmiş alanlar Developer planında | Yedek API adayı; gelişmiş plan ücretli. Coverage maç bazında kontrol edilmeli. |
| FootballAPI.net | Var | Takım xG, bazı maçlarda | Predicted lineup | Injury endpoint | Pregame markets/bookmakers | 7 günlük deneme; kart/checkout ve sonra ücretli plan | Kapsamı geniş aday; kalıcı ücretsiz kaynak değil. |
| Football Charts | Var | Ücretli planda 66 ligde yakın sezon xG | Yok | Yok | Ücretli planda kapanış market ortalamaları | Ücretsiz 200 istek/gün; kişisel kullanım ve atıf | Ücretsiz form/puan/fixture challenger; xG/odds ücretli. |
| StatsBomb Open Data | Seçili turnuvalar | Olay verisinden bağımsız xG modeli kurulabilir | Tarihsel kadrolar | Yok | Yok | Açık veri; atıf ve logo koşulu | Tarihsel model araştırması için güçlü; beş ligde güncel tam feed değil. |
| Open-Matchday | Var | Yok | Yok | Yok | Yok | Günlük CSV; non-commercial ve upstream şartları | Mevcut fikstür/sonuç katmanını sürdür. |
| Understat | Altı ligde tarihsel takım/oyuncu xG sayfaları | Var | Yok | Yok | Sayfa bazında olabilir | Resmî API/açık yeniden kullanım lisansı doğrulanmadı | Manuel çapraz kontrol; otomatik scraping ve depolama için hak netleşmeli. |
| StrikerAPI | Fikstür/maç eşleştirme | Ana ürün değil | Maç kadrosu | Sınırlı availability; yokluk sakatlık demek değildir | Opening/closing/line movement | 500 kredi/ay | Oran için düşük maliyetli aday; zaman damgası zorunlu. |

## Ayrıntılı doğrulama

### PitchAPI
Ücretsiz plan dokümanı 77 müsabaka, 44 endpoint, shot-level xG ve xGOT, lineups, 15.000 istek/gün ve güncel + önceki sezon erişimi bildiriyor. Aynı sağlayıcı servisinin broadcast/betting entegrasyonu için lisanslı feed olmadığını belirtiyor. Teknik erişim, bahis veya yeniden dağıtım hakkı anlamına gelmez. Gerçek beş lig fixture ID, response schema, predicted/confirmed lineup ve missing-xG testleri yapılmadan üretime alınmayacak.

### OpenFootAPI
Starter plan fixtures, competitions, standings ve search için 5.000 istek/ay sunuyor. Lineups, xG shot maps ve odds Developer planında. xG, ilgili maçta FotMob/Understat shot map verisi mevcutsa gelir; coverage değişebilir. /odds endpoint'i fair-odds benchmark sunar; gerçek bookmaker opening/closing odds olarak etiketlenmemeli. Yanıtların source/license metadata alanları saklanmalı. ID migration uyarıları nedeniyle eski fixture ID'leri otomatik varsayılmamalı.

### FootballAPI.net
Dokümanda predicted lineups, injuries, match statistics, takım xG ve pregame odds/markets/bookmakers listeleniyor. API anahtarı tek başına erişim açmıyor; plan ve bazı servislerde ayrıca aktivasyon/IP whitelist gerekebilir. Yedi günlük trial kart ve checkout gerektiriyor; trial sonrası dokümanda Starter £29/ay, Growth £99/ay, Pro £249/ay yazıyor. Kullanıcı onayı olmadan trial başlatılmayacak.

### Football Charts
Ücretsiz planda 200 istek/gün, güncel ve önceki sezon, fikstür/sonuç/tablo/form ve kendi olasılıkları var; xG ve odds yok. Personal plan €19/ay; 66 ligde yakın sezon maç xG/şut/istatistik ve kapanış market ortalamaları bildiriliyor. Kendi dokümanı modelinin bookmaker piyasasını yenmediğini söylüyor. Rakip benchmark olarak kullanılabilir; model tahmini doğrudan kopyalanmamalı. Ücretsiz plan kişisel kullanım/araştırma ve atıf içindir.

### StatsBomb Open Data
Seçili müsabakalar için maç, event, lineup ve 360 JSON dosyaları sağlıyor. Paylaşılan analizlerde StatsBomb kaynağı belirtilmeli ve logo koşulu gözetilmeli. Güncel beş lig maçlarının tam kapsamlı sürekli feed'i değildir; geçmiş dönemlerde bağımsız xG model araştırması için kullanılmalı.

## Uygulama mimarisi

1. Mevcut Open-Matchday + ESPN fikstür/sonuç katmanı korunur.
2. xG: PitchAPI ilk teknik deneme; OpenFootAPI ikinci sağlayıcı çapraz kontrolü. Gerçek maç bazlı coverage ölçülmeden üretim kaynağı ilan edilmez.
3. Kadro: confirmed XI ve predicted XI ayrı alanlarda tutulur. Her kayıt kaynak ve alınma zamanı ile saklanır.
4. Sakatlık-ceza: FootballAPI.net injury feed'i ancak plan/deneme erişimi sağlanırsa test edilir; aksi hâlde kulüp ve liglerin resmî duyuruları manuel kanıt olarak tutulur. Kadroda olmamak sakatlık kanıtı değildir.
5. Oran: StrikerAPI ve/veya FootballAPI.net gerçek bookmaker feed'i; OpenFootAPI fair-odds ve Football Charts market average ayrı veri türleridir. Opening, snapshot ve closing zamanları ayrılır.
6. Her gözlemde source, source_event_id, observed_at_utc, valid_at_utc, evidence_status, source_url, snapshot_sha256 ve license_status tutulur.
7. İki sağlayıcı farklı değer verirse ortalama alınmaz; disagreement kaydı açılır ve veri manuel incelemeye alınır.
8. Form/xG/Harman ayrımı korunur. Yeni kaynaklar challenger katmanında backtest edilir; skor kalibrasyonu ve prospective lock testleri geçmeden üretime alınmaz.

## Açık engeller

- Bu araştırma kamuya açık dokümanlara dayanır; API anahtarlarıyla gerçek maç sorgusu yapılmış değildir.
- Ücretsiz planların hiçbiri beş ligde tüm xG/kadro/odds alanlarını birlikte ve eksiksiz sağlamıyor.
- Ücretsiz, lisansı açık ve beş ligde tutarlı bir sakatlık-ceza + muhtemel XI + bookmaker odds kaynağı doğrulanamadı.
- 529 maçlık ana workbook değiştirilmemiştir.
- Model durumu HOLD / research-validation. Bu rapor hiçbir kaynağı üretim için onaylamaz.

## Resmî bağlantılar
- PitchAPI: https://pitchapi.dev/free-football-api
- PitchAPI API overview: https://pitchapi.dev/football-data-api
- OpenFootAPI: https://openfootapi.com/docs
- FootballAPI.net: https://footballapi.net/docs
- Football Charts: https://www.football-charts.com/developers
- StatsBomb Open Data: https://github.com/hudl/open-data
- Open-Matchday: https://github.com/oladeeayo/open-matchday
