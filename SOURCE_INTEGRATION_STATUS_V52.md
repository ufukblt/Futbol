# V52 — PitchAPI sözleşme doğrulaması ve CI kapsamı

Tarih: 2026-12-12

## Resmî sözleşme incelemesi
- PitchAPI OpenAPI 3.1 belgesi incelendi: https://pitchapi.dev/openapi.json
- Tarih uç noktası `GET /v1/date/{date}?status=all`; başarılı yanıt `data.matches` listesi.
- Maç detay, şutlar/xG, kadro, takım istatistikleri, olaylar, oyuncu istatistikleri ve advanced uç noktaları mevcut OpenAPI yollarıyla eşleşiyor.
- Yanıt zarfı `data`; hata zarfı `error`. Boş liste ve null, sıfır anlamına gelmez.
- Kadro yanıtında her takımın `confirmed` bayrağı korunmalı; false ise tahmin kadrosudur.

## V52 kod güvenliği
- `pitchapi_collector.py`: tarih endpoint'inden `data.matches` listesi gelmezse gün sessizce boş kabul edilmez; `data_shape_errors` kaydı açılır. Lig bazında sayımlar manifest'e eklenir.
- `test_pitchapi_collector.py`: hatalı response shape'in boş maç günü gibi raporlanmamasını doğrulayan mocked test eklendi.
- `.github/workflows/python-regression-tests.yml`: CI artık PitchAPI collector testlerini de StrikerAPI testleriyle birlikte çalıştırır.
- Canlı API isteği yapılmadı; API anahtarı bulunmadan gerçek provider kapsamı iddia edilmez.

## Veri entegrasyonu sınırı
PitchAPI ve StrikerAPI ham yanıtları public depoya/artifact'e yazılmıyor. Gerçek payload'ları inceleyip alan eşlemesi yapmak için özel ve izinli saklama alanı gerekir. Henüz provider ID → canonical match_key crosswalk doğrulanmadığından, veriler `normalized_data` veya 529 maçlık ana çalışma kitabına yazılmaz. Kaynak ID'leri birbirine çevrilmez; tahmin motoruna veri beslenmez.

## Açık kabul kapıları
1. GitHub Secrets'a `PITCHAPI_API_KEY` ve `STRIKERAPI_API_KEY` eklenmesi.
2. İki private probe'un gerçek beş lig örneklemesi.
3. Gerçek yanıt şemalarının ve coverage/freshness raporunun incelenmesi.
4. Sağlayıcı saklama/lisans koşullarının planlanan kullanım için teyidi.
5. Exact-only crosswalk ve staging adapter testleri.
6. 100+ prospective immutable pre-match lock ve kronolojik kalibrasyon.

Bu kapılar geçilene kadar model HOLD kalır. Form, xG ve Harman ayrı tutulur; canonical workbook değiştirilmez.
