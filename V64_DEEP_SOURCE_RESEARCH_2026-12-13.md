# V64 — Derinlemesine Veri Kaynağı Araştırması

**Araştırma tarihi:** 2026-12-13  
**Kapsam:** Premier League, La Liga, Bundesliga, Serie A, Ligue 1  
**Karar:** Kaynak envanteri güncellendi; canlı payload doğrulaması ve sağlayıcı kabulü hâlâ OPEN. Bu rapor hiçbir kaynağı üretime terfi ettirmez.

## 1. Yönetici özeti

Beş büyük lig için ücretsiz, tam kapsamlı, gerçek zamanlı, zaman damgalı ve bahis odaklı model kullanım hakları net tek bir sağlayıcı doğrulanamadı. En sağlıklı mimari, fikstür/sonuç, xG, kadro, sakatlık-ceza, oran ve maç istatistiklerini ayrı kaynak sınıflarında tutmak; her gözlemin kaynak ve zaman kanıtını saklamak; kaynaklar arası anlaşmazlıkları ortalamak yerine incelemeye almaktır.

En güçlü teknik aday StrikerAPI'nin league-stage crosswalk + shot-event PIT xG hattıdır; ancak 500 ücretsiz kredi/ay tüm beş lig ve tüm maçlar için yeterli değildir. OpenFootAPI Developer planı top-five xG/shot maps ve confirmed lineups sunan ücretli bir challenger olarak dikkat çekiyor; fakat her maçta xG bulunacağı garanti değil ve upstream kaynak lisansları yanıt bazında geçerli. PitchAPI'nin 11 Aralık 2026 tarihli koşulları API çıktılarının kullanımına geniş izin verse de ürün dokümanı bunun bahis entegrasyonu için lisanslı feed olmadığını açıkça belirtiyor; bu nedenle bahis iş akışına bağlanması yazılı açıklama olmadan onaylanamaz.

## 2. Kaynak bazında araştırma ve karar

### Fikstür ve sonuç

| Kaynak | Kapsam / teknik durum | Haklar ve sınırlamalar | V64 kararı |
|---|---|---|---|
| OpenFootball football.json | Beş büyük lig fikstür ve sonuç JSON'u; basit ve kolay çapraz kontrol | Veri deposu CC0 1.0 beyan ediyor. Günlük otomatik build, upstream Football.TXT'nin günlük güncellendiği anlamına gelmiyor. V64'te 2026/27 dosyalarının son içerik commit'i 22 Eylül 2026 idi. | Lisans açısından en temiz bağımsız kontrol; güncel içerik commit'i 72 saatten eskiyse sonuç doğrulamasında kullanılamaz. |
| Open-Matchday | Fikstür, sonuç ve bazı maç istatistikleri; günlük CSV | Bilgilendirme ve non-commercial kullanım; satma, alt lisanslama veya ticari feed sunma yasak. Alttaki ESPN, FotMob, football-data.co.uk vb. kaynakların hakları ayrıca geçerli. | Mevcut araştırma fikstür katmanında tutulabilir; ticari/üretim veri feed'i değil. |
| ESPN public endpoints | Fikstür, sonuç, event/summary ve bazı istatistikler; mevcut çapraz kontrol | İncelenen kamuya açık dokümanlarda genel bir açık veri lisansı veya yeniden kullanım izni doğrulanmadı. | Operasyonel çapraz kontrol; haklar netleşmeden kalıcı/dağıtılabilir veri kaynağı sayılmaz. |
| StrikerAPI list_games | Fikstür/sonuç; league ve knockout stage ayrımı, UTC kickoff ve provider game ID | 2 kredi/çağrı; model kullanımı ve saklama şartları StrikerAPI hesabı açıkken izinli. | Gerçek API ID ve lig-stage crosswalk için güçlü aday; gerçek beş-lig payload testi gerekli. |
| API-Football | Fikstür/sonuç, 100 istek/gün ücretsiz; sezon ve müsabaka kapsamı sınırlı olabilir | Sağlayıcı doğrudan yeniden satışı yasaklıyor; üçüncü taraf lig verileri için ticari hakları kendisinin vermediğini, betting platform/TV/fantasy kullanımlarında ek hak gerekebileceğini belirtiyor. | İkinci API challenger; lisans ve gerçek sezon/lig coverage incelemesi olmadan üretime alınmaz. |

OpenFootball deposu CC0 beyanı ve günlük build açıklaması yapıyor; fakat README, upstream Football.TXT girdilerinin otomatik günlük güncellenmediğini de açıkça söylüyor. V64'teki gerçek 2026/27 içerik commit'i 22 Eylül 2026 olduğundan, güncel dosya URL'sinden yeniden indirilmiş olması onu güncel sonuç kaynağı yapmaz.

### xG ve şut verisi

| Kaynak | xG türü ve kapsam | Lisans / zamanlama | V64 kararı |
|---|---|---|---|
| StrikerAPI get_events | Şut bazlı xG, xg_point_in_time, şut konumu, penalty flag; ayrıca kart, korner, faul ve diğer olaylar. get_events 10 kredi/maç. | xg_point_in_time önceki sezonlarla eğitilmiş modelle değerlenir; normal xg sezon içi yeniden değerlenebilir. Event/box-score verisi günlük güncellenir ve maç sonrası yaklaşık 1,5 gün yeniden çekilebilir. Kayıt bazında revision history yok. | Güncel beş lig PIT xG için ilk teknik aday. Gerçek snapshot'ı kickoff öncesinde kendimiz yakalamalıyız; xg_point_in_time tek başına tarihsel kayıt yakalama zamanını kanıtlamaz. |
| OpenFootAPI | Developer planında top-five xG ve shot maps; kaynak shot map varsa per-shot xG ve takım toplamı. Eksik maçta 404 feature_not_available dönebilir. | Developer 14 USD/ay ve 250.000 istek/ay. Her yanıt source/license metadata taşır; kaynak lisansı ayrı ayrı geçerli. İç model eğitimi ve saklama OpenFootAPI koşullarında izinli, ancak upstream lisansı bu izni daraltabilir. SLA yok. | Ücretli, güçlü ikinci challenger; maç bazlı coverage ve source/license metadata ölçülmeden xG ana kaynağı yapılmaz. |
| PitchAPI | 77 müsabaka; şut bazlı xG/xGOT, koordinatlar, olaylar ve kadro. Free: 15.000 istek/gün, güncel sezon + önceki sezon. | 11 Aralık 2026 koşulları API çıktısı için geniş ticari/iç kullanım ve türev eser izni veriyor; ancak API dokümanı bunun bahis entegrasyonu için lisanslı feed olmadığını söylüyor ve üçüncü taraf lig haklarını sağlayıcıya ait saymıyor. | Teknik olarak en kuvvetli ücretsiz xG adayı; bahis modelinde kullanım amacı için yazılı açıklama alınana kadar HOLD. |
| XGMind public archive | 25.494 maçta maç bazlı home/away xG; şut bazlı xG/npxG alanı doğrulanmadı. | CC BY 4.0; açık arşiv 30 gün gecikmeli. Son listelenen otomatik senkron 9 Aralık 2026. | Geçmiş model araştırması ve bağımsız benchmark; canlı maç önü xG kaynağı değil. |
| OpenPlay v0.1.0 | 26.536 maç, 41,6 milyon event, 669.404 xG'li şut; 2014/15–2025/26. Beş ligde event coverage yaklaşık %99,74–%99,98. | CC BY 4.0, atıf: “openplay (Noah Bair)”. Statik geçmiş veri; 2026/27 canlı sezonu yok. Upstream veri hakları ayrıca gözden geçirilmeli. | Tarihsel shot/xG araştırması için en güçlü açık challenger. |
| 11footy | Beş büyük lig; event, shot xG, lineups, takım/oyuncu istatistikleri; sezon sonrasında/round sonrası yeniden kurulur. | CC BY-NC 4.0; non-commercial only. Build timestamp, her maç kaydının geçmiş kickoff anında mevcut olduğunu kanıtlamaz. | Non-commercial tarihsel karşılaştırma; ticari kullanım için dışarıda. |
| StatsBomb Open Data | Seçilmiş turnuva ve sezonlarda event, lineup ve shot verisi; tüm beş ligin her sezonu değil. | Araştırma/analiz amacı ve yayınlarda StatsBomb atfı/logo koşulu. Genel ticari yeniden kullanım veya tüm ligleri kapsayan canlı feed izni değil. | Seçilmiş sezonlarda metodoloji ve xG model araştırması. |

StrikerAPI'nin kritik teknik ayrıntıları:
- get_events, her maç için 10 kredi; shot event içinde xg, xg_point_in_time, penalty ve konum alanları bulunuyor.
- list_games 2 kredi; stage=league ile normal lig maçları, stage=knockout ile eleme/kupa ayrılabiliyor. Kupa/Avrupa maçları lig formuna karıştırılmamalı.
- get_team_stats 5 kredi; dokümana göre sezon ortalamaları league ve cup aşamalarını birlikte içerebilir. Bu endpoint, league-only son beş maç xG geçmişinin yerine kullanılamaz.
- get_lineups 5 kredi; açıklanan ilk 11 ve yedekleri verir. Tahmin edilen kadro ile onaylanmış takım kağıdı ayrı tutulmalı.
- get_availability 5 kredi; 'absent' son iki veya daha fazla maç günü kadrosunda görülmemeyi anlatır. Bu sakatlık teşhisi değildir; sakat, cezalı, hasta, teknik tercih veya başka sebep olabilir.
- 500 ücretsiz kredi/ay: bir hedef maç için iki takımın beşer önceki maçının tamamı farklıysa 10 maç × 10 kredi = 100 kredi. Beş ligde birer hedef maç için 50 event çağrısı = 500 kredi; beş league schedule sorgusu için 10 kredi daha gerekir. Toplam 510 kredi, ücretsiz kotayı aşar. Dört geçmiş maç/takım kullanılırsa yaklaşık 410 krediye sığabilir ama V63'ün beş maçlık xG tamlık koşulunu karşılamaz. Odds, lineup ve availability çağrıları buna dahil değildir.

Önemli zaman kuralı: StrikerAPI'nin xg_point_in_time alanı xG modelinin sezon içi gelecek verisiyle yeniden eğitilmesini önlemeye yöneliktir; ancak provider'ın geçmiş shot kaydını bizim tarihsel tahmin cutoff'umuzdan önce hangi anda yayınladığını tek başına kanıtlamaz. Geçmiş backtestte gerçek point-in-time kanıtı için V64'ün kendi pre-kickoff snapshot'ı, yakalama zamanı ve SHA-256 kaydı gerekir. Kayıt bazlı revizyon geçmişi bulunmadığından, sonradan indirilen güncel cevap eski tahmin anının aynısı kabul edilemez.

### Kadro, sakatlık ve ceza

| Kaynak | Ne sağlar | Kritik sınırlama | Karar |
|---|---|---|---|
| Kulüp ve liglerin resmî duyuruları | Basın toplantısı, sakatlık açıklaması, ceza kararı, maç günü kadrosu ve resmî ilk 11 | Tek bir merkezi, standart beş-lig sakatlık API'si değil; her kayıt için yayın zamanı ve kaynak URL'si gerekir. | Sakatlık/ceza için birincil kanıt. |
| StrikerAPI get_lineups | Açıklanan ilk 11, yedekler ve değişiklikler; 5 kredi | Genellikle maç öncesi takım kağıdı kulüpçe açıklandıktan sonra; tarihsel lineup, gelecekteki tahmin kadrosu değildir. | Onaylanmış ilk 11 için aday. |
| StrikerAPI get_availability | Son maç günü kadroları, ilk 11/oynama dakikası, eksik kalınan maç sayısı ve kart bilgileri; 5 kredi | 'Absent' nedeni açıklamaz; sakatlık olarak etiketlenemez. | Yalnızca squad-presence sinyali; injury feed değil. |
| API-Football | Injuries endpoint: injured/suspended gibi nedenler; yaklaşık 4 saatte bir güncelleme. Lineups: kapsanan müsabakalarda yaklaşık 20–40 dakika önce, aksi durumda maç sonrası gelebilir. | Coverage müsabaka bazında değişir; sezon kısıtlı; lig hakları ve betting use için ek izinler söz konusu olabilir. | Çapraz kontrol adayı; her lig için coverage flag ve pre-match timestamp zorunlu. |
| 11footy / OpenPlay | Tarihsel kadro ve oyuncu dakikaları | Canlı sakatlık kanıtı değil; 11footy non-commercial. | Yük/rotasyon geçmişi için tarihsel araştırma. |

Bir oyuncunun kadroda bulunmaması sakatlık değildir. V64 kayıt sözlüğü CONFIRMED_INJURED, CONFIRMED_SUSPENDED, DOUBTFUL, ILLNESS_REPORTED, RETURNED_TO_TRAINING, ABSENT_REASON_UNKNOWN ve PROBABLE_LINEUP/CONFIRMED_STARTING_XI durumlarını ayrı tutmalıdır. Her kayıt source_url, published_at_utc, captured_at_utc ve valid_for_kickoff_utc taşımadan model girdisi olamaz.

### Oran ve piyasa verisi

| Kaynak | Piyasa geçmişi | Kullanım hakkı / kısıt | V64 kararı |
|---|---|---|---|
| StrikerAPI | get_odds: maç 5 / gün 10 kredi; get_line_at_time 5; get_line_movement 10. Doküman üst liglerde maç başına 14–22 bookmaker snapshot'ı, çoğunlukla kickoff'tan 1–2 hafta önce ile yaklaşık 10 dakika önce arasında olduğunu söylüyor. | Kendi model/backtest ve türetilmiş ürün kullanımına hesap açıkken izin veriliyor; ham/bulk odds feed dağıtımı yasak. 'final' satırında captured_at null ise gerçek yakalama zamanı bilinmiyor ve strict PIT özelliği olarak kabul edilmemeli. | Özel, düşük hacimli odds araştırması için ilk aday; snapshot timestamp null olan kayıtlar pre-match feature setinden çıkarılır. |
| OddsRelay | Açılış/kapanış, fiyat hareketleri, bookmaker ve exchange geçmişi; archive 17 Ekim 2026 UK/IE ve 16 Kasım 2026 diğer listelenen bölgelerden başlıyor. | Kişisel kullanım self-serve; her türlü Business ve şirket içi kullanım için Enterprise Order gerekir. | Yalnızca kesin kişisel kullanım ise deneme/araştırma; iş kullanımı varsa Enterprise olmadan dışarıda. |
| API-Football | Pre-match odds endpoint; bookmaker/market coverage fixture bazında değişebilir. | 100 istek/gün ücretsiz; terms, üçüncü taraf veri haklarının sağlayıcı tarafından verilmediğini ve betting platform entegrasyonunda ek lisans gerekebileceğini söylüyor. | İkinci odds snapshot challenger; true open/close geçmişi kanıtlanmadan opening/closing denmez. |
| Football Charts | Personal plan xG ve kapanış 1X2/O-U/BTTS market ortalamaları sunuyor; 25 istek/gün anahtarsız ücretsiz, kişisel araştırma planı ücretli. | Kişisel kullanım/araştırma; market average, her bookmaker için ham açılış-kapanış serisi değildir. | Yalnızca bağımsız kapanış-piyasa benchmark'ı. |
| OpenFootAPI | Odds endpoint model-derived fair odds ve implied probabilities; gerçek bookmaker fiyatı olarak tanımlanmıyor. | Developer plan ücretli; kaynak metadata ve upstream rights geçerli. | Bookmaker odds kaynağı değil; ayrı fair-odds challenger. |

Odds kabul kuralları: bookmaker, market, selection, line, decimal_odds, published_at, captured_at, timezone, fixture ID ve source snapshot hash zorunlu. Aynı bookmaker/market/timestamp için tam 1-X-2 yoksa no-vig 1X2 hesaplanmaz. Tek snapshot opening/closing hareketi değildir. Kickoff'ta veya sonrasında yakalanmış oran pre-match modele girmez. StrikerAPI'nin 'opening' tanımı elde tuttuğu ilk capture'dır; bookmaker'ın ilk kez fiyat açtığı an olmak zorunda değildir.

### Korner, kart, şut ve hakem

- StrikerAPI get_events shots/cards/set_pieces/fouls/corners verisini tek maç event listesinde sunuyor; 10 kredi/maç. Event type ve takım tarafı doğrulanmalı; bir maçta eksik event listesi sıfır korner veya sıfır kart olarak yorumlanamaz.
- API-Football fixture statistics listesinde shots, corner kicks, fouls, offsides, possession, yellow/red cards bulunuyor. İstatistik coverage ve fixture response'u lig/maç bazında kontrol edilmeli.
- OpenPlay tarihsel event/shot datası CC BY 4.0 ve beş ligde yüksek event coverage sağlıyor; güncel 2026/27 feed'i değil.
- 11footy maç istatistiklerinde league report ve feed katmanlarını ayırıyor; rapor katmanı ligler için kullanılabilir, ancak CC BY-NC 4.0 kısıtı var.
- Hakem ataması için bu araştırmada beş ligde güncel, lisansı net ve makine tarafından çekilebilir tek bir kaynak doğrulanmadı. Resmî lig maç merkezi/atama duyuruları kaynak bazında izlenmeli; atama yoksa referee UNKNOWN kalmalı.

## 3. Kaynak kullanım hakları — önemli düzeltmeler

1. PitchAPI koşulları 11 Aralık 2026 tarihinde güncellenmiş ve API çıktısının ticari/iç kullanımına geniş izin veriyor. Bununla birlikte aynı ürünün API dokümanı 'betting integration için licensed feed değil' diyor ve üçüncü taraf lig haklarını sağlamadığını belirtiyor. Eski V64 notundaki 'yazılı izin olmadan hiçbir ticari kullanım' ifadesi fazla geneldi; yeni karar alan bazlıdır: özel araştırma için teknik probe düşünülebilir, betting integration/dağıtım için yazılı açıklama gerekir.
2. OpenFootAPI koşulları iç istatistik araştırması, model eğitimi, değerlendirme ve saklamaya izin veriyor; ancak her yanıttaki meta.sources ve meta.license ile upstream kaynak lisanslarının ayrıca taşınmasını şart koşuyor. API'nin kendi koşulları upstream lisansı genişletemez.
3. API-Football free planının 100 istek/gün ve çok sayıda endpoint içermesi, lig/organizasyon haklarını vermez. Terms üçüncü taraf lig haklarının kullanıcı tarafından doğrulanması gerektiğini ve betting platform entegrasyonunda ek izin gerekebileceğini açıkça belirtiyor.
4. OddsRelay self-serve ücretli planları kişisel kullanım içindir. Business için, şirketin kendi iç araştırma/model kullanımı dahi Enterprise Order gerektirir. Kullanım sınıfı netleşmeden ücretli plan alınmamalı.
5. Open-Matchday non-commercial derleme; upstream sağlayıcı hakları ayrıca geçerli. OpenFootball CC0 veri deposu; OpenPlay CC BY 4.0; 11footy CC BY-NC 4.0. Bu lisanslar birbirinin yerine geçmez.

## 4. V64 için önerilen kaynak mimarisi

### A. Fikstür ve sonuç
- Birincil operasyonel fixture crosswalk: mevcut Open-Matchday + ESPN karşılaştırması, ancak non-commercial ve hakları sınırlı olarak etiketli.
- Bağımsız açık lisans doğrulaması: OpenFootball CC0; ancak içerik commit yaşı 72 saati aşıyorsa skor doğrulamasında STALE.
- StrikerAPI list_games: private provider crosswalk ve stage/team ID teyidi; gerçek payload testinden sonra eklenir.
- Hiçbir kaynak tek başına sonucu overwrite etmez; anlaşmazlık ayrı gözlem olarak saklanır.

### B. xG
- Tarihsel açık araştırma: OpenPlay (CC BY 4.0) + XGMind (CC BY 4.0), ayrı provider namespace ve ayrı model kolu. 11footy yalnızca non-commercial audit ortamında.
- Güncel beş-lig PIT shot xG: StrikerAPI get_events + exact list_games(stage=league) crosswalk; gerçek capture time ve SHA-256 ile özel depoda.
- OpenFootAPI Developer, bütçe onaylanırsa ikinci xG/lineup challenger. Her maç için meta.sources, license, xG completeness ve 404 coverage raporlanır.
- PitchAPI, betting workflow için yazılı intended-use açıklaması gelene kadar ana modele bağlanmaz.
- Farklı sağlayıcıların xG değerleri tek ortalamada birleştirilmez; her sağlayıcı ayrı xG arm olarak test edilir.

### C. Kadro ve eksikler
- Onaylanmış XI: resmî kulüp/lig duyurusu ve StrikerAPI get_lineups çapraz kontrolü; API-Football coverage flag ikinci kontrol.
- Muhtemel XI: ayrı PROBABLE etiketi; confirmed XI ile karıştırılmaz.
- Sakatlık/ceza: resmî kulüp/lig/disciplinary kaydı birincil; API-Football injuries yardımcı sinyal. StrikerAPI availability sadece squad-presence; injury teşhisi değildir.

### D. Oran
- İlk teknik aday StrikerAPI: pre-match snapshot history ve odds; null capture time veya kickoff sonrası yakalanan kayıtlar strict PIT için elenir.
- OddsRelay ancak kullanım kişisel ise self-serve araştırma; iş/ürün kullanımı Enterprise yazılı sözleşme olmadan yok.
- API-Football odds yalnızca ayrı challenger; true opening/closing serisi ve bookmaker coverage ayrıca kanıtlanır.
- Odds yoksa EV ve market hareketi UNKNOWN kalır; olasılık üretmek için bookmaker odds kullanılmaz.

### E. Korner/kart/şut/hakem
- StrikerAPI events ve API-Football fixture statistics current challenger; OpenPlay historical benchmark.
- Hakem için resmi atama kanıtı yoksa UNKNOWN; takım/lig ortalamasından hakem adı veya kart profili türetilmez.

## 5. Canlı provider test protokolü — sonraki kaynak aşaması

Her sağlayıcı için gerçek API key, gerçek cevap ve her beş ligde ayrı test olmadan coverage PASS verilmeyecek.

1. **Kimlik:** lig/season/stage, provider fixture ID, home/away team ID, kickoff UTC ve exact crosswalk. Fuzzy eşleştirme yok.
2. **Zaman:** source event/publication time, provider captured_at, V64 first_seen_at, retrieval time ve source changelog. Null captured_at strict historical PIT değildir.
3. **xG:** her maç için shots count, shot xG sum, xg_point_in_time coverage, penalty flag coverage, home/away totals, missingness ve duplicate event IDs.
4. **Kadro:** probable/confirmed role, lineup publication time, captured time, bench and formation; confirmed XI yalnızca resmi team sheet kanıtıyla.
5. **Eksikler:** injury/suspension reason, official URL, publication and capture time. Absent squad member is not injury.
6. **Odds:** bookmaker × market × selection × line × timestamp; opening/closing yalnızca provider history bunu açıkça sunuyorsa.
7. **İstatistik:** shots, shots on target, corners, cards, fouls için null vs zero ayrımı ve provider method/layer kaydı.
8. **Haklar:** provider terms version/date, upstream source/license, storage duration, model training, derived outputs, raw data retention and redistribution permission.
9. **Kararlılık:** en az üç ayrı toplama penceresinde her lig için coverage/freshness tekrar ölçülür; tek başarılı cevap üretim kabulü değildir.
10. **Gizlilik:** key yalnızca özel GitHub Actions Secret/private env; raw payload public repo/artifact'a çıkmaz. Yalnızca onaylanmış aggregate coverage raporu paylaşılır.

## 6. Açık engeller

- Gerçek API anahtarları bu araştırma sırasında kullanılmadı; hiçbir sağlayıcıya canlı çağrı yapıldığı iddia edilmiyor.
- StrikerAPI free quota, tüm hedef maçların beşer önceki xG maçlarını, kadro ve odds verilerini aynı ayda kapsamaya yetmiyor.
- OpenFootAPI xG/lineup için Developer plan gerekir; her maçta shot map bulunacağı garanti değil.
- PitchAPI betting-integration sınırı ve upstream league rights netleştirilmeden betting model pipeline'ına alınamaz.
- API-Football third-party competition rights ve betting use izni net değil.
- OddsRelay business/internal-business kullanımı Enterprise gerektiriyor.
- Beş ligde güncel ve lisansı açık injury feed, tüm maçlarda xG, eksiksiz bookmaker opening/closing ve hakem atamalarını tek başına sağlayan ücretsiz kaynak bulunamadı.
- OpenFootball current-season content stale; Open-Matchday non-commercial; ESPN license unresolved.

## 7. Kaynaklar — resmî doküman ve lisans sayfaları

- PitchAPI terms (11 Dec 2026): https://pitchapi.dev/terms
- PitchAPI football API / 77 competitions / shot xG / betting-feed limitation: https://pitchapi.dev/football-data-api
- PitchAPI API reference: https://pitchapi.dev/docs
- StrikerAPI timing and rights: https://strikerapi.com/docs/timing-and-rights
- StrikerAPI usage rights: https://strikerapi.com/docs/usage-rights
- StrikerAPI get_events: https://strikerapi.com/docs/get-events
- StrikerAPI get_lineups: https://strikerapi.com/docs/get-lineups
- StrikerAPI get_availability: https://strikerapi.com/docs/get-availability
- StrikerAPI get_team_stats: https://strikerapi.com/docs/get-team-stats
- StrikerAPI list_games: https://strikerapi.com/docs/list-games
- StrikerAPI get_odds: https://strikerapi.com/docs/get-odds
- StrikerAPI get_line_at_time: https://strikerapi.com/docs/get-line-at-time
- StrikerAPI get_line_movement: https://strikerapi.com/docs/get-line-movement
- OpenFootAPI docs: https://openfootapi.com/docs
- OpenFootAPI terms: https://openfootapi.com/terms
- OpenFootAPI pricing: https://openfootapi.com/pricing
- API-Football pricing: https://www.api-football.com/pricing
- API-Football terms: https://www.api-football.com/terms
- API-Football docs: https://www.api-football.com/documentation_v3
- OddsRelay terms: https://oddsrelay.io/terms
- OddsRelay historical odds docs: https://oddsrelay.io/docs/guides/historical-odds
- OpenFootball README: https://github.com/openfootball/football.json
- OpenFootball CC0: https://github.com/openfootball/football.json/blob/master/LICENSE.md
- OpenFootball commit history: https://github.com/openfootball/football.json/commits
- Open-Matchday license and attribution: https://github.com/oladeeayo/open-matchday
- OpenPlay repository: https://github.com/nlbair/openplay
- OpenPlay v0.1.0 release: https://github.com/nlbair/openplay/releases
- XGMind public archive: https://github.com/ddzyx/xgmind-football-xg-dataset
- 11footy dataset and CC BY-NC 4.0 terms: https://github.com/fm-devlab/11footy-dataset
- StatsBomb Open Data: https://github.com/hudl/open-data

## 8. Nihai karar

**Kaynak araştırması: dokümantasyon ve lisans incelemesi tamamlandı; canlı veri doğrulaması tamamlanmadı.**

Bir sonraki işlem sırası: (1) mevcut Open-Matchday/ESPN/OpenFootball kaynağının güncel dosya bazlı freshness doğrulaması, (2) StrikerAPI için tek ve bütçesi önceden hesaplanmış beş-lig örnek probe, (3) API anahtarı olmadan denenebilen OpenFootAPI public/demo katmanının sadece fixture/metadata kontrolü, (4) ücretli plan veya yeni abonelik gerektiren hiçbir işlem için kullanıcı adına satın alma yapılmadan teknik coverage/rights raporu. Ancak bunlardan sonra model parity, SQLite production ops ve walk-forward aşamalarına dönülecek.

**Faz 2, model promotion, ana dal merge ve tarihsel arşiv değişikliği yoktur.**

## 9. StrikerAPI coverage-ledger recheck — 2026-12-13

The provider's own Data Atlas explicitly states that coverage is a product claim, not a freshness signal; operational freshness is tracked separately. V64 must therefore evaluate both coverage and data-status freshness independently.

- **Fixtures/results:** marked Available from 2001/02 to current for every match listed.
- **Lineups and box scores:** marked Partial. Full box-score history begins at different dates by league; lineups are not a guarantee that every field is present for every fixture.
- **Match events:** marked Partial. Goals/substitutions broadly present, cards from 2011/12, and shots/fouls/corners/offsides from 2012/13; provider reports about 70–75 events per match from 2013/14.
- **Shot locations/xG:** marked Partial. Complete from 2013/14 in most leagues, with exceptions: Premier League 2012/13 only about three-quarters of matches; Champions League and Europa League coverage remain incomplete for some seasons; a season's xG is null if more than one-fifth of matches have few shots logged. The five target leagues are broadly covered but per-season/per-match completeness still needs measurement.
- **Odds:** marked Partial. Daily feed has one or two books per match since 2024/25; the deeper archive has opening/closing from June 2020 for 16 competitions, with 6–8 books per match in most competitions since 2022/23. This is materially better than assuming a stable multi-book daily feed.
- **Implication:** StrikerAPI remains the strongest single technical candidate for current shot xG and odds, but it is not a complete all-field five-league feed. For each fixture, V64 must persist event count, shot count, missing-xG fraction, provider data-status timestamp, odds book count and lineup availability. `AVAILABLE` in the atlas never overrides a stale dataset status or missing fixture-level fields.

Source: https://strikerapi.com/docs/atlas

## 10. Real public-source baseline observed on main — 2026-12-13 06:56 UTC

An actual scheduled GitHub Actions run (49079193912) fetched public sources on the main branch. This is real observed data, but it checked out main commit `b2a1b817...`, not the later V64 feature branch, and used the older candidate reconciliation method.

- Open-Matchday: 15/15 CSV files fetched for five leagues.
- ESPN: 75/75 scoreboard requests fetched across a 15-day window; 72 events returned.
- Older reconciliation: 72/72 rows marked `MATCHED`, but each was explicitly labelled a name/date candidate requiring review. This is not the later strict 21-day V64 reconciliation acceptance gate.
- Normalized snapshot: 1,752 fixtures and 11,090 observations; zero orphan observations and zero invalid/missing observation timestamps.
- Latest actual result by league: Premier League 6 Dec 2026 (stale at evidence time); La Liga, Bundesliga, Serie A and Ligue 1 11 Dec 2026 (fresh under the 72-hour rule at evidence time).
- Completed-match home/away goals populated 100% in every league. Shots, shots on target, corners, yellow cards and red cards populated 100% in Premier League and 98.69–99.29% in the other leagues.
- Actual observed xG/xGA, big chances, lineups, injury evidence, StrikerAPI availability, bookmaker odds and odds movement remained 0 observed values across all five leagues. Their state is UNKNOWN/NULL, not zero.

Therefore the public snapshot validates only the fixture/result and completed-match-statistics layer. It does not validate xG, future fixture coverage, team news or odds. The Premier League latest-result lag must block its current-form calculations until a newer result is observed. Full details are in `V64_LIVE_PUBLIC_SOURCE_BASELINE_2026-12-13.md`.

Evidence: https://github.com/ufukblt/Futbol/actions/runs/49079193912

## 11. PIT xG probe eligibility clarification — 2026-12-13

The private StrikerAPI workflow's 300-credit shot-event budget intentionally samples three prior home/away venue matches per target team. This is useful for verifying event payload shape, exact IDs, point-in-time shot xG presence, hashes and source freshness. It is not a complete five-match xG history and must not be promoted into the V63 last-five feature. The collector and model loader now require five complete league-stage venue matches before producing/accepting provider team-strength inputs. Three- or four-match samples remain diagnostic only and yield no model-ready provider rows.

For one target fixture in each of the five leagues, five previous home matches plus five previous away matches can require 50 distinct event calls (500 credits), plus five league-stage history calls (10 credits). Team overlap may reduce actual unique event calls, but that reduction must be measured from exact IDs rather than assumed. The free monthly allowance cannot guarantee this full five-match sample even before odds, lineup, availability or status calls. No partial sample is filled with zeros or relabelled as five matches.


## 10. Private StrikerAPI workflow budget and eligibility boundary

The existing private provider workflow intentionally uses `strikerapi_pit_game_crosswalk.py --last 3` and a 300-credit PIT event cap, plus a 125-credit odds/movement cap. It is a narrow endpoint/field coverage probe designed to remain under the documented 500-credit free monthly allowance. It is **not** a five-match xG model validation: V63 requires complete xG for each team's last five prior matches. The probe summary now labels this explicitly as diagnostic-only and below model eligibility.

At the maximum sample, five target fixtures (one per league) can consume up to 30 unique prior-match event calls × 10 credits = 300 credits, plus schedule/crosswalk and odds calls. A complete five-prior-match sample for both teams across five distinct target fixtures can exceed the free allowance (up to 510 event+schedule credits before odds). Do not silently reduce the model's five-match requirement to fit the free quota; keep xG/Harman50 null when the complete window is unavailable.

Source workflow: `.github/workflows/phase1-strikerapi-provider-probe.yml`.

## 11. Direct upstream result-file freshness verification

Directly inspected the Open-Matchday repository `build_summary.json` and the five current-season `results_2627.csv` files, rather than relying only on the V64 normalized snapshot:

- Upstream build summary `generated_utc`: **2026-12-12 14:19:45 UTC**. At the V64 readiness assessment time (2026-12-13 10:56 UTC), the build content was about 20.6 hours old. It is within the collector's 72-hour upstream-build freshness threshold, but that does not imply all league results are current.
- Latest result dates in the upstream build summary and direct CSV rows: Premier League **6 Dec**; La Liga **11 Dec**; Bundesliga **11 Dec**; Serie A **11 Dec**; Ligue 1 **11 Dec**.
- Direct inspection of all five `results_2627.csv` files found no 12 Dec result rows, while the corresponding `fixtures_2627.csv` files contain 12 Dec fixtures. This independently confirms the 21 overdue unresolved fixtures identified in the normalized V64 snapshot; the issue is upstream content incompleteness, not merely a local normalization failure.
- The 13 Dec 06:56 V64 source download timestamp is newer than the upstream build timestamp. A fresh retrieval of unchanged CSV bytes must not be treated as a fresh result feed.

The feature-branch `collect_free_data.py` already downloads `build_summary.json`, validates its season and timezone-aware generation timestamp, records its SHA-256 and per-league latest-result dates, and embeds that metadata in the snapshot manifest and each dataset record. The prospective lock runner now requires this upstream build provenance, verifies its freshness/hash, and checks that each normalized league latest-result date matches the upstream summary. The overdue-fixture gate remains an independent completeness check.

Direct source files: https://github.com/oladeeayo/open-matchday/blob/master/build_summary.json ; https://github.com/oladeeayo/open-matchday/tree/master/data

## 12. PitchAPI technical probe upgraded (not live-run)

Official PitchAPI `/matches/{id}/shots` documentation confirms each shot has `team_id`, `expected_goals` (0–1), and optional `expected_goals_on_target`; shots are grouped by period. Team xG must be reconstructed by summing `expected_goals` per side, and npxG must exclude `situation=Penalty`. Missing xGOT is undefined, not zero. The official docs advertise 15,000 requests/day on the Free plan and shot-level xG across its 77 competitions, but this remains a provider claim until the actual five-league payload sample is measured.

The private collector now records an explicit match index with league, kickoff, home/away team IDs and status. Added `pitchapi_coverage_report.py` to inspect the private raw payloads and emit only sanitized per-league counts: shot xG field completeness, matches with complete team-side xG, five-match team history coverage, confirmed vs predicted lineups, statistics and event endpoint coverage. The private workflow runs the collector and coverage report, writes aggregate output to GitHub Actions summary, and deletes raw payloads from `/tmp` without uploading artifacts.

This is the strongest no-cost technical xG probe candidate found so far, but it is not yet accepted as a betting integration feed. PitchAPI's terms permit broad API output use, while its product docs explicitly state it is not a licensed betting-integration feed and does not grant third-party league rights. The workflow has not been run because no PITCHAPI_API_KEY secret is configured in the repository. Even a complete five-match xG response remains research-only until intended-use rights are clarified; do not merge PitchAPI xG with StrikerAPI or another provider.

Official field reference: https://pitchapi.dev/docs/shots ; https://pitchapi.dev/xg-api ; https://pitchapi.dev/terms ; https://pitchapi.dev/football-data-api

The PitchAPI collector now enforces a 45-day maximum date span before making any request, protecting the free daily quota from an accidental oversized backfill. The coverage report verifies each private raw payload against its recorded SHA-256 before reading it; a corrupt or mismatched payload is excluded from xG coverage.


## 13. Football Charts — second public result-source challenger

Official provider documentation and coverage pages were reviewed on 2026-12-13.

- REST base: `https://api.football-charts.com/api/v1`. League codes are `premier`, `spain1`, `germany1`, `italy1`, `france1`; the provider's public catalogue lists current and previous seasons.
- No-key REST access is documented at 25 requests/day per IP. A free key raises this to 200/day after email confirmation. The free tier is for personal projects/research with attribution (“Data by football-charts.com”); raw redistribution is not permitted. The provider says apps, sites, bots or channels used by others require its Commercial plan.
- Free tier provides fixtures, results, tables, goal timing and its own public model probabilities. It does **not** provide match xG/statistics, live scores, lineups, player data or bookmaker odds.
- Personal plan is €19/month (or €49 one-off through July 2027) and provides historical seasons, match statistics including team xG, shots, corners and cards, plus market-average closing odds. Official docs list xG/statistics for 66 leagues and show xG from 2022/23 for each of the five target top flights. The odds are market-average closing values, not bookmaker-level opening/closing histories. The public provider model's probabilities are a benchmark only and must not be substituted for V64 model predictions.
- Provider claims daily data refresh at about 06:00 UTC. The API payload exposes source URL, attribution and fetched time; the current V64 probe explicitly checks whether per-match update timestamps are present. A daily fetch timestamp is not proof that each historical record was available at an earlier forecast cutoff. Strict historical point-in-time use requires our own dated snapshots and source hashes.
- Source independence is not yet certified. Every league's returned source URL and attribution must be inspected; if it resolves to the same upstream source already used by another V64 arm, it is not counted as an independent cross-check.
- Added `footballcharts_acceptance_probe.py`, `test_footballcharts_acceptance_probe.py` and manual workflow `.github/workflows/phase1-footballcharts-public-probe.yml`. The probe is capped at 11 requests per run (catalog + results + fixtures for five leagues), sends no Authorization header in no-key mode, retains only sanitized counts/timestamps/hashes, and never uploads raw responses.
- This probe is a public fixtures/results coverage test, not proof of xG, injury, lineup, odds or referee coverage. It has not been live-dispatched from this environment; mocked regression tests do not count as provider payload evidence.

Decision: **ACCEPTANCE PROBE READY / LIVE SOURCE VALIDATION OPEN.** Use as a candidate independent results/fixtures source only after a real run confirms five-league catalog, season, endpoint status, attribution, source URLs, freshness and score reconciliation. Keep its xG/statistics/closing-odds fields unavailable on the free tier. Do not buy Personal or Commercial without explicit approval.

Official references: https://www.football-charts.com/developers ; https://www.football-charts.com/match-statistics ; https://www.football-charts.com/csv-downloads ; https://www.football-charts.com/free-football-data .

## 14. OpenFootAPI — five-league feature challenger

Official documentation, coverage explorer, pricing and terms were reviewed on 2026-12-13.

- Competition IDs documented for the target leagues: `comp_premier_league_eng`, `comp_laliga_es`, `comp_bundesliga_de`, `comp_serie_a_it`, `comp_ligue_1_fr`.
- Starter: 5,000 requests/month for fixtures, results, competitions, standings and search. Developer: USD 14/month, 250,000 requests/month, events, confirmed lineups, and xG/shot maps for the five target leagues (best-effort per match).
- The documented xG endpoint returns shot rows and per-shot xG where a source shot map exists. A resolved match without a usable shot map can return `404 feature_not_available`; a successful fixture or lineup request does not imply xG exists.
- Every response carries `meta.sources`; each competition carries its applicable licence. OpenFootAPI terms permit internal statistical research, model training, evaluation, validation and long-term caching of lawfully received responses. They explicitly do not grant rights to redistribute upstream provider feeds; upstream licence obligations remain attached.
- The service disclaims guaranteed availability/freshness and has no SLA. Therefore provider plan-level coverage is not accepted as fixture-level coverage.
- Added `openfootapi_acceptance_probe.py`, `test_openfootapi_acceptance_probe.py` and manual workflow `.github/workflows/phase1-openfootapi-acceptance-probe.yml`. The probe uses explicit competition IDs, checks per-match xG/lineup/events responses, extracts source/licence metadata and timestamps, hashes responses, sanitizes match IDs, and does not persist or upload raw payloads. Without a user secret it uses the provider's published public demo key (Starter-equivalent, 30 requests/minute), paced at 2.1 seconds/request. Developer-only endpoints are expected to return plan restrictions without a Developer key. A configured `OPENFOOTAPI_API_KEY` overrides the public demo key.
- No OpenFootAPI key has been configured and no live API payload has been accepted. Mocked tests establish parser behaviour only.

Decision: **TECHNICAL CHALLENGER / LIVE PAYLOAD AND RIGHTS AUDIT OPEN.** Free Starter may be used to test fixture/result coverage. Developer is a possible second xG/lineup challenger only after per-match source/licence metadata, 2026/27 sample coverage and intended-use rights are reviewed. No purchase or provider promotion has occurred.

Official references: https://openfootapi.com/docs ; https://openfootapi.com/coverage ; https://openfootapi.com/pricing ; https://openfootapi.com/terms .


## 15. Free-source re-audit — 2026-12-13 (no paid tiers)

This pass explicitly excludes paid Developer plans, trials, and any provider whose free plan does not cover the intended feature. Provider marketing claims are not accepted as coverage evidence; only real payloads and rights checks can promote a source.

### 15.1 11footy dataset — NOT YET DOWNLOADABLE / HOLD

- Repository: https://github.com/fm-devlab/11footy-dataset
- The README advertises 115,000 matches, five top leagues, shots with xG, lineups, match events, team/player statistics, referee records and absence/suspension tables. Its declared data licence is CC BY-NC 4.0, non-commercial only.
- The repository's only public commit is dated 2026-11-10. CHANGELOG.md still says Unreleased and describes the first public release as forthcoming. .gitignore excludes the database and CSV data assets because they are intended to ship as release assets, not git files. The current repo tree contains schema/docs/checksum declarations, not the promised database/CSV payloads.
- Therefore the advertised data has not passed a download, checksum, row-count, current-season or fixture-level coverage test. Do not ingest it and do not count it as an available source yet.
- Even after release, CC BY-NC 4.0 is not an unrestricted commercial-use licence. Keep it out of any commercial product absent separate permission.

Decision: RESEARCH CANDIDATE ONLY / NOT AVAILABLE FOR INGESTION.

### 15.2 openplay — STRONG HISTORICAL xG/EVENT CANDIDATE / RIGHTS HOLD

- Repository: https://github.com/nlbair/openplay ; release data-v0.1.0 is marked preview and dated 2026-11-03.
- Published coverage: Premier League 4,556/4,560 matches (99.91%); La Liga 4,559/4,560 (99.98%); Serie A 4,549/4,561 (99.74%); Bundesliga 3,670/3,672 (99.95%); Ligue 1 4,229/4,236 (99.83%). The snapshot covers 2014/15–2025/26, not 2026/27.
- Release claims 26,536 matches with event data, 41.6 million events and 669,404 shots with xG. It includes match, event, lineup, player-match, team-match and shot tables plus explicit known-gap/data-issue files. The release states CC BY 4.0 and attribution openplay (Noah Bair).
- xG is the maintainer's own shot model, not an upstream provider xG field. This is useful as an independent historical model benchmark, not as a live current-season feed.
- The repository README does not identify the original event-data provider. A secondary source audit reports match URLs in the data point to WhoScored pages; WhoScored's upstream data rights are not addressed in the openplay README. The uploader's CC BY declaration alone is not sufficient evidence that all upstream rights are cleared for our intended use.
- Before ingestion, inspect the release's licence and metadata, verify checksums and sample rows, and obtain/confirm the upstream rights basis. If rights remain unclear, use only as a research lead and do not promote to model inputs.

Decision: HISTORICAL COVERAGE IS PROMISING / UPSTREAM RIGHTS AND PAYLOAD QA OPEN.

### 15.3 XG Mind public archive — HISTORICAL MATCH-LEVEL xG CANDIDATE

- Repository: https://github.com/ddzyx/xgmind-football-xg-dataset ; DOI: https://doi.org/10.7910/DVN/IJ84J8
- The actual GitHub CSV was read and parsed: 25,595 rows, from 2023-01-18 through 2026-11-13. After filtering both league name and country to avoid similarly named competitions, the five target leagues account for 6,719 rows: Premier League (England) 1,432; La Liga (Spain) 1,469; Bundesliga (Germany) 1,170; Serie A (Italy) 1,450; Ligue 1 (France) 1,198. Of these, 500 rows fall on/after 2026-08-01: PL 100, La Liga 119, Bundesliga 81, Serie A 110, Ligue 1 90; all five have latest observed date 2026-11-08.
- For the five target leagues, latest observed match date in the file is 2026-11-08. This is a historical archive with a stated 30-day lag cutoff, not a source for current upcoming fixtures or the latest matchweeks.
- Fields include anonymised match ID, date, league/team names, score, team-level xg_home/xg_away, shots, shots on target, corners and possession. It does not provide shot-level xG, lineups, injuries, odds or referee assignments. Match IDs are anonymised, so cross-source joins must use carefully verified league/date/team mapping and remain unresolved when ambiguous.
- The repository advertises CC BY 4.0; Harvard Dataverse catalogue metadata also lists CC BY 4.0. However the GitHub archive reports 25,595 xG rows while the Dataverse catalogue description reports an earlier 4,000-fixture / 3,811-xG release. Version/snapshot identity and upstream source methodology must be reconciled before use.
- This can help retrospective xG benchmarking after row-level reconciliation. It cannot close the current xG freshness blocker.

Decision: HISTORICAL CROSS-CHECK CANDIDATE / VERSION, PROVENANCE AND MATCH-JOIN QA OPEN.

### 15.4 open-matchday — CURRENT FREE RESULTS/STATISTICS CANDIDATE

- Repository: https://github.com/oladeeayo/open-matchday
- The five current-season result CSVs were fetched from GitHub and parsed. Current 2026/27 rows observed: Premier League 140 (latest result 2026-12-06); La Liga 151 (latest 2026-12-07); Bundesliga 109 (latest 2026-12-11); Serie A 141 (latest 2026-12-11); Ligue 1 118 (latest 2026-12-11).
- The repository documents daily rebuilds, results, fixtures, half-time scores, goal minutes and match stats including shots, fouls, cards and corners. Its README says detailed stats are present on about 19% of result rows; corner splits are reported for the top-10 leagues. It explicitly has no xG, lineups, injuries, odds or play-by-play.
- Its own terms describe informational/non-commercial use and say upstream provider rights remain with the providers. Its source set includes ESPN, OpenLigaDB, fixturedownload, football-data.co.uk, FotMob and Soccerway. Source attribution is available per row, but upstream terms must still be honoured; do not treat the compilation's terms as overriding upstream restrictions.
- This is useful as a free current fixture/result cross-check, with field-level missingness preserved. Do not infer stats for blank fields.

Decision: CURRENT FIXTURE/RESULT CROSS-CHECK CANDIDATE / UPSTREAM RIGHTS AND ROW-LEVEL QA OPEN.

### 15.5 OpenFootball football.json — PUBLIC-DOMAIN FIXTURE/RESULT BACKUP

- Repository: https://github.com/openfootball/football.json ; licence file declares CC0 1.0.
- It covers the five target leagues with fixtures and results in JSON and no API key. The project says its generated JSON is auto-refreshed daily, but its upstream Football.TXT league sources are not themselves automatically refreshed daily.
- It contains no xG, match statistics, lineups, injuries or odds. Use only as an independent fixture/result cross-check after checking actual current-season rows and source freshness.

Decision: CC0 RESULTS BACKUP / FRESHNESS CHECK REQUIRED.

### 15.6 Other free-tier candidates and exclusions

- football-data.co.uk provides free historical results, match stats and opening/closing odds, but its own data page restricts use to private individuals and explicitly excludes commercial/data-training products using automated bots, scrapers or AI. Do not feed it into the automated V64 model pipeline.
- StatsBomb Open Data is free for selected research use and includes events/lineups for selected competition-seasons. It is not full five-league coverage. Its terms request source attribution and use of the StatsBomb logo when publishing analysis. Keep as a limited research benchmark only.
- API-Football's official Free plan is USD 0 with 100 requests/day and lists fixtures, lineups, injuries, odds and statistics. Per-league/season feature coverage varies and the provider says coverage=true does not guarantee complete match-level availability. Third-party dataset QA reports its expected_goals field behaves as a shots-zone formula rather than a shot-level xG model. Do not accept it as the V64 xG source; it may only be considered for a small free-key coverage probe of other fields.
- football-data.org Free covers the five target top flights within its 12-competition list, but its free tier provides delayed scores, fixtures and tables, not xG or advanced match statistics. It may serve as a low-priority result cross-check only.
- PitchAPI advertises a EUR 0 plan with a free key, 15,000 requests/day, shot-level xG, lineups and events for 77 competitions. However its own terms page says it is not a licensed feed for betting integration. Because V64 is used for betting-oriented predictions, exclude it from model ingestion. Its event-feed provenance is also not sufficiently identified in the reviewed public documentation.

### 15.7 Source architecture decision

1. Current fixtures/results: retain the existing Open-Matchday + ESPN reconciliation path; evaluate OpenFootball CC0 as an independent result cross-check.
2. Historical xG: test XG Mind's 30-day-lag archive for row-level historical benchmarking, not current locks.
3. Historical event/shot xG: keep openplay as a candidate pending upstream rights clarification and payload checksum/QA.
4. Do not accept 11footy until its actual release assets exist and pass verification.
5. No free source found in this pass closes current five-league xG, lineups, injury, bookmaker odds and referee coverage simultaneously.
6. No paid tier, developer plan, paid trial, or source with a stated prohibition on betting integration is approved.
7. Missing fields remain NULL/UNVERIFIED. No source is promoted into model inputs on documentation claims alone.

Research references: https://github.com/fm-devlab/11footy-dataset ; https://github.com/nlbair/openplay ; https://github.com/ddzyx/xgmind-football-xg-dataset ; https://github.com/oladeeayo/open-matchday ; https://github.com/openfootball/football.json ; https://www.football-data.co.uk/data ; https://github.com/hudl/open-data ; https://www.api-football.com/pricing ; https://www.football-data.org/pricing ; https://pitchapi.dev/terms .


## 16. xG recovery decision — archive evidence and lawful refresh path (2026-12-13)

### 16.1 Existing user-owned xG data was overlooked in the previous blocker wording

The user's existing canonical 529-match workbook contains 529 complete paired xG rows through 2026-11-21. Its source inventory labels the data as xGTables v1 CSV / Sportmonks, split PL 107, La Liga 124, Serie A 114, Bundesliga 88, Ligue 1 96. This is a valid preserved legacy dataset, not an empty xG archive. It remains source-separated and is not overwritten.

The separate FUTBOL_MODEL_XGMIND_TAMAMLANDI_QA_V1.xlsx contains an XG Mind raw snapshot retrieved 2026-12-04 13:58:52 UTC: 4,000 total rows; 1,670 five-league rows; 1,667 complete paired xG rows; 3 five-league rows missing xG; latest five-league match date 2026-11-28. Harvard Dataverse catalog metadata identifies the XG Mind dataset under CC BY 4.0. These records can support historical prior features for fixtures whose kickoff is after the recorded snapshot retrieval time; they are not current xG for the latest matches.

### 16.2 xGTables 2026/27 automated refresh is explicitly prohibited

The xGTables Data page states that 2026/27 Sportmonks data is displayed on its pages but is not available to download and may not be copied or collected by automated means. Therefore:
- Preserve the existing 529 xGTables/Sportmonks values as a user-owned legacy source snapshot.
- Do not automate the xGTables /data/v1 CSV endpoints or scrape its current-season pages.
- Do not use xGTables current-season figures as an automated refresh source.
- Its historical 2017/18–2025/26 Understat archive is a separate downloadable historical dataset and a different xG model; it is not interchangeable with current Sportmonks values.

Official source terms: https://www.xgtables.io/data/ and https://www.xgtables.io/sources/.

### 16.3 Public XG Mind CC BY 4.0 archive — actual file parsed

The current public GitHub CSV was fetched and parsed, with country-qualified competition matching to avoid similarly named leagues:
- 25,595 rows in the full archive.
- 6,719 rows for the five target leagues: PL 1,432; La Liga 1,469; Bundesliga 1,170; Serie A 1,450; Ligue 1 1,198.
- 6,719/6,719 five-league rows have both xG values present in this snapshot.
- 500 rows fall on/after 2026-08-01: PL 100; La Liga 119; Bundesliga 81; Serie A 110; Ligue 1 90.
- All five target leagues' latest match date in this archive is 2026-11-08. The archive README states a 30-day distribution lag; on 2026-12-13 this league-qualified data is 35 days old.
- The archive provides match-level team xG, results, total shots, shots on target, corners and possession. It does not provide shot-level xG, lineups, injuries, odds or referee assignments. IDs are anonymized, so the model must use exact league/date/team identity only and leave unresolved matches unmatched.

Existing V64 team alias registry exact normalized matching currently resolves 96/96 distinct 2026/27 teams in this archive: PL 20/20; La Liga 20/20; Bundesliga 18/18; Serie A 20/20; Ligue 1 18/18. The seven previously unresolved names were added as explicit XG Mind aliases only where the existing Open-Matchday/ESPN/OpenFootball registry already established the corresponding canonical team ID. All 96 current-season teams now resolve exactly; no fuzzy matching is used.

### 16.4 Provider disagreement confirms separate source series are mandatory

The existing 529-row xGTables/Sportmonks archive and the XG Mind 2026-12-04 snapshot produced 183 exact league/date/home/away overlaps using direction-preserving exact normalized names. Across those 183 joins, mean absolute xG difference was approximately 0.275 for home teams and 0.210 for away teams (median 0.224 and 0.153; maxima 1.150 and 0.941). This is not a basis for averaging providers. Keep XGMind, Sportmonks and any historical Understat/openplay series as separate source-specific features and evaluate them independently.

### 16.5 Implemented no-cost xG ingestion path

Added:
- collect_xgmind_archive.py — downloads the public CC BY 4.0 XG Mind archive, validates schema and IDs, filters the five leagues by both league and country, hashes the exact payload, preserves missing xG as blank, records retrieval time and lag policy, and writes source-specific match rows plus a manifest.
- test_collect_xgmind_archive.py — checks league-country filtering, source hash/license metadata, missing xG preservation, duplicate IDs, future-dated rows, negative values, exact alias mapping, same-day exclusion, stale history, post-kickoff snapshot rejection and lag-policy review.
- The manual free-source probe now runs the collector, reports per-league coverage and prior-feature eligibility, and retains the filtered CC BY 4.0 match archive plus derived prior features as a 30-day audit artifact.
- The prior-feature builder resolves only exact normalized aliases already present in the V64 registry; it calculates each team's last 10 available xG-for/xG-against observations strictly before kickoff, requires the source snapshot to predate kickoff, and marks data unusable when the team's latest xG match is older than 45 days. Missing or unmatched values remain blank/HOLD.

This collector is an ingestion and feature-generation layer only. It has not been wired into Form, xG, Harman50 or V26 model inputs, has not changed any model weights, and has not produced prospective locks. CI and a real manual workflow run remain acceptance gates. The 30-day archive lag means this is a lagged xG history source, not a feed for the most recent 30 days of match events.

### 16.6 xG decision

**Approved for source-level ingestion and xG-only draft feature generation: XG Mind public CC BY 4.0 archive plus the preserved 2026-12-04 bootstrap.** CI, live source fetch, 96-team exact mapping, point-in-time priors and xG-only forecast QA have passed. Production promotion remains gated by upstream provenance/rights sign-off, independent walk-forward calibration and prospective lock evidence. Keep the existing 529-match xGTables/Sportmonks dataset intact as legacy data; do not automate its 2026/27 refresh. Do not average providers. No paid plan, API key, trial or purchase is required for the XG Mind path.

References:
- XG Mind GitHub dataset: https://github.com/ddzyx/xgmind-football-xg-dataset
- Harvard Dataverse catalog / CC BY 4.0 metadata: https://datasetcatalog.nlm.nih.gov/dataset?q=0003511337
- xGTables data restriction: https://www.xgtables.io/data/
- xGTables source declaration: https://www.xgtables.io/sources/


### 16.7 Immediate bootstrap from the user's existing XG Mind snapshot

The user's existing QA workbook already contained a usable team-state table, which was extracted rather than searched for again:
- 96 current five-league teams: Premier League 20, La Liga 20, Bundesliga 18, Serie A 20, Ligue 1 18.
- Every team has 10 valid last-match XG Mind observations.
- Per-team latest xG match dates range from 2026-11-20 to 2026-11-28; on 2026-12-13 the ages are 15–23 days.
- All 96 source team names now resolve to V64 canonical team IDs using exact, explicit XG Mind aliases. No fuzzy joins.
- Snapshot retrieval is 2026-12-04 13:58:52.698345 UTC; the bootstrap is eligible only for fixture kickoffs strictly after this timestamp. Same-day/future xG observations are excluded.
- Added data/xgmind/bootstrap_team_state_2026-12-04.csv (96 rows) and adjacent manifest with source hash, bootstrap CSV SHA-256, source attribution and CC BY 4.0 licence.
- Added build_xgmind_bootstrap_priors.py. It verifies the CSV SHA-256 and licence, checks all 96 exact aliases, validates last-10 counts and xG values, and creates fixture-specific prior features only when both teams have valid history and their latest xG match is no older than 45 days.
- Added test_xgmind_bootstrap_priors.py and integrated the bootstrap path into offline_model_engine.py as a separate XG Mind xG model input. It requires both source snapshots to predate the input cutoff, each team's latest xG match to be strictly before kickoff, and team xG age <=45 days. It cannot be blended with StrikerAPI or the live archive path.
- Added score_xgmind_priors.py to emit a separate DRAFT_XG_ONLY_NOT_LOCKED forecast file from eligible prior features. These outputs are not merged into Form, Harman50 or V26 and do not create frozen predictions.
- The 2026-12-13 live run after input-cutoff correction generated 137 eligible bootstrap forecasts; only fixtures whose kickoff was after the actual run cutoff were included. See Section 16.8 for full QA and per-league counts.



### 16.8 Live xG source merge and forecast QA — 2026-12-13

Latest verified feature-branch run: https://github.com/ufukblt/Futbol/actions/runs/49108626111 ; retained artifact ID 16673677626.

**Source A — current public lagged archive**
- 6,719/6,719 five-league match rows have complete home/away xG; latest match date 2026-11-08, archive age 35 days at retrieval.
- 61 draft xG-only forecasts passed the 45-day freshness and strict input-cutoff gates.
- Per league: Premier League 16, La Liga 15, Bundesliga 12, Serie A 15, Ligue 1 3.

**Source B — 2026-12-04 bootstrap team-state snapshot**
- 96/96 current teams exact-mapped; all 96 have 10 valid last-10 xG observations.
- Team latest-xG dates range 2026-11-20 to 2026-11-28. The run input cutoff was 2026-12-13T12:19:11.897153Z.
- 137 draft xG-only forecasts passed the strict cutoff and 45-day gates.
- Per league: Premier League 52, La Liga 26, Bundesliga 15, Serie A 32, Ligue 1 12.
- The 932 other future fixture rows were held by stale/insufficient history; 683 rows were correctly rejected because kickoff was already before the current input cutoff.

**Independent output QA**
- Both forecast files have unique canonical fixture IDs, positive expected-goal lambdas, normalized 1X2 probability sums, kickoffs after the actual input cutoff, and latest team xG dates strictly before kickoff.
- Maximum team xG age: 45 days for bootstrap, 44 days for the public archive.
- All 61 public-archive fixture IDs also occur in the 137-fixture bootstrap set; the bootstrap adds 76 fixtures.
- On the 61 overlapping fixtures, mean absolute lambda differences are 0.212 (home) and 0.221 (away); top exact-score agreement is 59%. This is expected from different snapshot dates and demonstrates why the sources must remain separate. Do not average the two outputs. Use the fresher 4 Dec team-state bootstrap as the primary current-window source; retain the 30-day-lag public archive as the refresh/secondary comparison path.

**Code and test status**
- offline_model_engine.py accepts separate --xgmind-bootstrap and --xgmind-live-priors inputs and rejects simultaneous provider blending.
- score_xgmind_priors.py emits xG-only draft outputs for either source. Forecast status remains DRAFT_XG_ONLY_NOT_LOCKED.
- Latest Python regression: 289 tests, 1 pre-existing skip, all other tests passed (run 49108630449).
- Source collector tests: 32 passed (run 49108630411).
- Offline Model QA: 76 passed (run 49108475510).
- No model weights, frozen locks, Form, Harman50 or V26 outputs were changed. No merge or production promotion occurred.

Decision: XG source discovery and fixture merge are solved for the current 45-day window. Remaining work is walk-forward calibration, verifying upstream rights/provenance for production use, and refreshing before the bootstrap age gate expires. The xG-only forecasts remain draft and are not betting recommendations.
