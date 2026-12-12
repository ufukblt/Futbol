# V53 — Tahmin kilidi ve normalize veri bütünlüğü

Tarih: 2026-12-12

## Tamamlanan kod kontrolleri
- `forecast_locker.py` artık V1 lock şemasıyla uyumlu zorunlu alanları denetler: created_at_utc, data_quality, source_snapshot_ids ve ayrı model tahminleri.
- Tahmin nesnesinde form, xg ve harman50 anahtarları ayrı ayrı bulunmalıdır. Mevcut olmayan model `null` kalabilir; modeller birbirine karıştırılamaz.
- created_at_utc, input_cutoff_utc değerinden ileri olamaz. Böylece cutoff öncesi veri toplandığı iddia edilip sonradan hazırlanmış kayıt kilitlenemez.
- Forecast lock testlerine eksik model ve cutoff sonrası oluşturulma negatif testleri eklendi.
- `adapt_source_snapshots.py` aynı lig/tarih/ev/deplasman anahtarına sahip yinelenen fixture satırlarını sessizce ezmek yerine hata verir.
- Adapter için yinelenen fixture regresyon testi eklendi.
- Provider regression workflow; PitchAPI, StrikerAPI, forecast locker ve normalized adapter testlerini çalıştıracak şekilde genişletildi.

## Doğrulama sınırı
Bu V53 değişikliklerinin ardından GitHub Actions run sonucu bu oturumda henüz alınamadı; bu nedenle yeni test paketini PASS olarak raporlamıyorum. Önceki V52 provider regression run #10, PitchAPI ve StrikerAPI mocked testleri için SUCCESS idi. Yeni workflow kapsamının çalışması ayrıca doğrulanmalı.

## Henüz yapılamayanlar
- Gerçek PitchAPI/StrikerAPI API çağrısı: hesap sahibinin GitHub Secrets anahtarları yok.
- Gerçek response schema incelemesi ve provider ID -> canonical match_key eşlemesi: özel ham veri örnekleri yok.
- Provider ham verisinin kalıcı saklanması: public repository'ye ham yanıt veya hassas türetilmiş veri yazılmayacak; özel ve lisans koşulları uygun saklama alanı gerekli.
- Sakatlık/ceza doğrulaması: beş lig için lisanslı, ücretsiz ve doğrulanmış tek bir kaynak henüz teyit edilmedi. Resmî kulüp/lig açıklaması kaynak ve zaman damgasıyla ayrı manuel kanıt olarak tutulmalı.
- Prospective forecast locks: canonical workbook runner ortamına güvenli şekilde bağlanmadan ve gerçek maç önü kaynakları gelmeden oluşturulmayacak.

## Model kararı
HOLD / RESEARCH ONLY. 529 maçlık canonical workbook değiştirilmedi. Form, xG ve Harman50 ayrı; eksik xG veya kadro sıfıra/sağlam oyuncuya dönüştürülmez. 100+ prospective immutable lock ve kronolojik kalibrasyon olmadan model terfi ettirilmez.

## V53 ek düzeltme — saha bazlı xG örnekleme
- StrikerAPI weekly probe, ev sahibi için `venue=home`, deplasman takımı için `venue=away` ile son beş maç xG/xGA ister.
- Coverage özeti venue bilgisini ayrı saklar; iki tarafın iç/dış saha örnekleri birbirine karıştırılmaz.
- StrikerAPI dokümanında `get_team_stats` için venue filtresi ve bu filtreye göre son N maç semantiği doğrulanmıştır.
- Sağlayıcı, standart xG değerlerinin sezonlar arası yeniden değerlenebildiğini; tarihsel backtest için `xg_point_in_time` alanının gerektiğini bildirir. Bu nedenle standart `xg_for/xg_against` alanları tarihsel backtest girdisi olarak kullanılmayacaktır.
- Örnekleme testleri home/away venue değerlerini kontrol edecek şekilde güncellendi. Yeni test çalışması henüz PASS olarak doğrulanmadı.

## V53 ek bütçe koruması
- StrikerAPI beş lig örneklemesinin tam olarak başlayabilmesi için minimum 11 kredi gerekir: data status (1) + beş lig schedule (10).
- Önceki 10 kredi alt sınırı son lig schedule isteğini sessizce atlayabilirdi. Probe ve CLI artık 11 altındaki bütçeyi reddeder; özel workflow açıklaması 11–125 aralığını gösterir.
- Bu koruma kısmi lig örneklemesinin yanlışlıkla beş lig kapsamı gibi yorumlanmasını önler.

## V53 ek aşama — kaynak kanıtlı sakatlık/ceza/kadro kayıt katmanı
- `availability_evidence.py` eklendi. Sakatlık, ceza, genel uygunluk ve kadro durumlarını zaman damgalı kaynak kanıtıyla doğrular.
- Kayıtlar lig, takım, oyuncu, kanıt türü, durum, kaynak türü, HTTPS kaynak adresi, yayın zamanı, yakalama zamanı ve hedef maç başlama zamanını zorunlu tutar.
- `confirmed_starter` ile `predicted_starter` ayrı durumlar; `confirmed_out` ancak kaynak kaydıyla girilebilir. Eksik kaynak/oyuncu bilgisi yokluğu sakatlık sayılmaz.
- Kanıtın yayın zamanı yakalama zamanından, yakalama zamanı maç başlangıcından sonra olamaz.
- Yinelenen kanıt kayıtları hash ile tespit edilir; geçersiz satırlar raporlanır.
- `test_availability_evidence.py` altı doğrulama testiyle CI'a eklendi.
- Bu katman şu anda yalnızca kanıt deposu/kalite kapısıdır; tahmin motoruna otomatik veri aktarımı kapalıdır. Henüz gerçek oyuncu kanıtı toplanmadığı için sakatlık kapsamı tamamlandı denemez.

## V53 son doğrulama — 2026-12-12
- GitHub Actions run #37: SUCCESS.
- 46 test çalıştı; sonuç: OK.
- Test kapsamı: PitchAPI collector, StrikerAPI collector ve beş lig probe, forecast locker, normalize fixture adapter, offline model çekirdeği, lig bazlı alias eşlemesi, tarihsel research validation ve availability evidence validator.
- Workflow artık `requirements.txt` dosyasındaki bağımlılıkları kurmadan test başlatmaz.
- Run: https://github.com/ufukblt/Futbol/actions/runs/48976299273
- Önceki #34 koşusunda bulunan eksik `openpyxl` kurulumu CI'a eklendi; #37'de tüm 46 test geçti.
