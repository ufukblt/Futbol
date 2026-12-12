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
