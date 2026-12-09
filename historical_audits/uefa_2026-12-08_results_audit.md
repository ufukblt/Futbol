# Avrupa maç denetimi — 8 Aralık 2026

## Kapsam ve veri statüsü
Bu kayıt, kullanıcı tarafından sağlanan Mackolik sonuç ekranı ile 8 Aralık maçları için sohbet içinde son kez verilen skor tahminlerini karşılaştırır. Sonuç ekranında görülen skorlar sonuç kaynağıdır; tahminler maç öncesi konuşma kaydıdır. Bu doküman yeni model tahmini değildir.

Önemli metodoloji düzeltmesi: Bu dokuz maçın önceki skorları Form/xG/Harman50 motorunun çıktısı değildi. Önceki yanıt bunları güncel dış verilerle niteliksel olarak değerlendirmişti. Bu nedenle bu dokuz maç, 529 maçlık beş yerel lig backtestine eklenemez ve Form/xG/Harman50 model performansını ölçmez.

## Tahmin-sonuç denetimi
| Maç | Son tahmin | Sonuç | 1X2 | Tam skor | Ev gol mutlak hata | Dep gol mutlak hata |
|---|---:|---:|---|---|---:|---:|
| Viking–Feyenoord | 2-1 | 3-2 | Doğru | Hayır | 1 | 1 |
| Villarreal–Sabah | 2-0 | 4-2 | Doğru | Hayır | 2 | 2 |
| AEK–Galatasaray | 1-1 | 3-3 | Doğru | Hayır | 2 | 2 |
| Roma–Sporting CP | 2-1 | 0-0 | Yanlış | Hayır | 2 | 1 |
| Aston Villa–PSG | 1-2 | 1-1 | Yanlış | Hayır | 0 | 1 |
| Barcelona–Man City | 2-1 | 2-1 | Doğru | Evet | 0 | 0 |
| Bayern–Slavia Prag | 2-1 | 3-5 | Yanlış | Hayır | 1 | 4 |
| Man United–Leipzig | 1-2 | 1-1 | Yanlış | Hayır | 0 | 1 |
| Napoli–Club Brugge | 2-1 | 2-1 | Doğru | Evet | 0 | 0 |

## Ölçülen sonuçlar
- Maç sayısı: 9
- 1X2 doğru: 5/9 = 55.56%
- Tam skor: 2/9 = 22.22%
- Takım başına mutlak gol hatası (MAE): 20/18 = 1.111
- Maç toplam gol mutlak hata ortalaması: 20/9 = 2.222

Bu örneklem çok küçüktür. Başarı oranı genellenemez; bahis getirisi veya olasılık kalibrasyonu ölçülmemiştir.

## Hata teşhisi — kanıt ve hipotezi ayır
Gözlenen:
1. Dört maçta 1X2 tercihi yanlıştı: Roma–Sporting, Aston Villa–PSG, Bayern–Slavia, Man United–Leipzig.
2. Yüksek gollü üç maçta (Viking, Villarreal, AEK) skor tahmini iki takımın golünü de düşük tahmin etti.
3. Bayern–Slavia maçında deplasman takımının gol üretimi ciddi biçimde düşük tahmin edildi.
4. Beraberlik biten iki maçta (Villa–PSG ve United–Leipzig) deplasman galibiyeti seçildi.
5. Tam skor isabeti iki maçta gerçekleşti.

Kanıtlanmamış hipotezler:
- Bağımsız Poisson'un düşük skor bağımlılığını yakalayamaması;
- favori/underdog gücünün veya deplasman etkisinin yanlış kalibrasyonu;
- erken gol/kırmızı kart gibi oyun durumu etkileri;
- Avrupa takımlarının yerel lig verilerinden farklı performansı.
Bu dokuz sonuç tek başına bu nedenleri kanıtlamaz. Kırmızı kart, penaltı, ilk gol ve zaman damgalı olay verileri bu denetim girdisinde bulunmadığından nedensel açıklama yapılmamıştır.

## Düzeltici kararlar
1. Avrupa kupası maçları beş yerel lig motoruna zorla sokulmayacak. Ayrı Avrupa katmanı, yalnızca aynı kulübün doğrulanmış Avrupa maçlarını ve rekabet seviyesi düzeltmesini içeren yeterli geçmiş varsa tahmin üretecek.
2. Her tahminde üç ayrı çıktı tutulacak: Form, xG ve Harman50. Bunlardan biri eksikse Harman50 üretilmeyecek.
3. Skor tahmini yanında tam 1X2 olasılıkları ve ilk üç skor olasılığı kaydedilecek. Tek skor seçimi olasılık dağılımının yerini almayacak.
4. Beraberlik ve düşük skor bağımlılığı için Dixon–Coles benzeri düzeltme yalnızca kronolojik eğitim penceresinde fit edilip, dokunulmamış sonraki pencerelerde doğrulanırsa eklenebilir. Bu denetimden parametre ayarlanmayacak.
5. Favori güveni, takım adı/itibarına göre değil; model olasılığı, piyasa olasılığı (marjı çıkarılmış), kadro etkisi ve veri kalitesiyle sınırlandırılacak.
6. xG, kadro, sakatlık, oran ve olay verilerinin her biri kaynak, çekim zamanı ve kapsama alanıyla saklanacak. Eksik alanlar null kalacak.
7. Bu dokuz maç geriye dönük audit olarak saklanacak; geçmiş tahminler değiştirilmeden kalacak. Model eğitimi veya kalibrasyon verisine dahil edilmeyecek.

## Terfi kararı
NO PROMOTION. Bu dokuz maç hiçbir modelin parametrelerini değiştirmek veya modeli terfi ettirmek için kullanılmayacak. Avrupa katmanı ayrı tarihsel veri ve ileriye dönük kilitli tahminler biriktirdikten sonra değerlendirilecek.
