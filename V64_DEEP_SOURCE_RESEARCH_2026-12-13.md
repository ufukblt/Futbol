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
