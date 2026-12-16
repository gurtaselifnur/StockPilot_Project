# İzlenebilirlik Tablosu

Her gereksinimin hangi testlerle doğrulandığını gösterir. Gereksinim dokümanına eklenecektir.

**Durum:** 16 Aralık 2026 itibarıyla GitHub'daki dallardan derlenmiştir. Testler eklendikçe güncellenmelidir.

**Test ID önekleri:** TC-ARZ (Arzu), TC-SEV (Sevde), TC-PEL (Pelin), TC-BUS (Buse), TC-ELF (Elif)

**Kısaltmalar:** U = unit test, I = integration test, P = performans testi, M = manuel kontrol (demo sırasında)

## Fonksiyonel gereksinimler

| Gereksinim | Kısa açıklama | Testler | Durum |
|---|---|---|---|
| FR-01 | Giriş ve çıkış | TC-ARZ-01 (U), TC-ARZ-03 (I) | ✅ |
| FR-02 | Üç rol, bir kullanıcıya birden fazla rol | TC-ARZ-05 (U) | ✅ |
| FR-03 | Rol bazlı yetkilendirme | TC-ARZ-04 (I) | ✅ |
| FR-04 | Stok değiştiren her işlemin denetim kaydı | – | ⏳ Arzu (denetim kaydı dinleyicisi) |
| FR-05 | Kullanıcı ve rol yönetimi (isteğe bağlı) | – | İsteğe bağlı |
| FR-06 | Ürün kaydı, benzersiz stok kodu | TC-SEV-01 (U), TC-SEV-03 (U), TC-SEV-04 (I) | ✅ |
| FR-07 | Ürün arama | TC-SEV-04 (I) | ✅ |
| FR-08 | Barkodla / stok koduyla bulma | TC-SEV-04 (I), TC-SEV-05 (I) | ✅ |
| FR-09 | Lokasyon tanımlama (dolap / çekmece) | – | ⏳ Sevde |
| FR-10 | Tedarikçi kaydı ve termin süresi | – | ⏳ Sevde |
| FR-11 | Minimum stok seviyesi | TC-SEV-02 (U) | ✅ |
| FR-12 | Mal kabul | – | ⏳ Pelin |
| FR-13 | Çıkış ve çıkış türleri | – | ⏳ Pelin |
| FR-14 | Transfer | – | ⏳ Pelin |
| FR-15 | Stok yalnızca hareketle değişir | – | ⏳ Pelin |
| FR-16 | Kullanılabilir miktardan fazla çıkış yapılamaz | TC-BUS-02 (U) | ✅ (Pelin'in çıkış testi de eklenmeli) |
| FR-17 | Eşzamanlı işlemlerde tutarlılık | – | ⏳ Pelin |
| FR-18 | Rezervasyon oluşturma | TC-BUS-01 (U), TC-BUS-05 (U) | ✅ |
| FR-19 | Eldeki / ayrılmış / kullanılabilir ayrımı | TC-BUS-01 (U) | ✅ |
| FR-20 | Teslimde satış çıkışı, iptalde serbest bırakma | TC-BUS-03 (U), TC-BUS-04 (U) | ✅ |
| FR-21 | Ayrılmış mal satılamaz, stoğu tutan rezervasyon gösterilir | TC-BUS-02 (U) | ✅ |
| FR-22 | Sayım, fark otomatik hesaplanır | TC-BUS-06 (U) | ✅ |
| FR-23 | Yeniden sayım | TC-BUS-10 (U) | ✅ |
| FR-24 | Nedensiz düzeltme kaydedilemez | TC-BUS-07 (U) | ✅ |
| FR-25 | Düzeltme Yönetici onayıyla stoğa yansır | TC-BUS-08 (U), TC-BUS-09 (U) | ✅ |
| FR-26 | Düzeltme geçmişi | TC-BUS-11 (U) | ✅ |
| FR-27 | Minimumun altına düşünce öneri | TC-ELF-05, 06, 07, 08 (U) | ✅ (otomatik tetikleme testi eklenecek) |
| FR-28 | Öneri miktarı formülü | TC-ELF-01, 02, 03, 04, 09 (U) | ✅ |
| FR-29 | Önerilerin tedarikçiye göre gruplanması | TC-ELF-10 (U), TC-ELF-13 (U) | ✅ |
| FR-30 | Öneriyi talebe çevirme, talep durumları | TC-ELF-11, 12, 13, 14 (U) | ✅ |
| FR-31 | Teslim alınan talepten mal kabul (isteğe bağlı) | – | İsteğe bağlı |
| FR-32 | Ana ekran özeti (isteğe bağlı) | – | İsteğe bağlı |

## Fonksiyonel olmayan gereksinimler

| Gereksinim | Kısa açıklama | Testler | Durum |
|---|---|---|---|
| NFR-01 | 3000 kayıtta arama 1 saniyeden kısa | TC-SEV-06 (P) | ✅ |
| NFR-02 | Transaction ve iyimser kilit | – | ⏳ Pelin |
| NFR-03 | Sunucu tarafında girdi doğrulama | TC-BUS-05, TC-BUS-07, TC-ELF-12, TC-SEV-02 (U) | ✅ |
| NFR-04 | Bir stok hareketi en fazla 3 adımda | – | M (demo) |
| NFR-05 | Hareket ve düzeltme kayıtları silinemez | – | ⏳ Pelin |
| NFR-06 | Arayüz Türkçe | – | M (demo) |

## Planlanan integration testleri (Buse)

Pelin'in `StockService` sınıfı develop'a girdikten sonra eklenecek:

| Test | Senaryo | Gereksinimler |
|---|---|---|
| TC-BUS-12 (I) | 10 adetlik üründe 8 adet rezerve edilir; 5 adetlik satış çıkışı reddedilir (B-10) | FR-16, FR-21 |
| TC-BUS-13 (I) | Sayım farkı onaylanınca gerçek bakiye değişir ve denetim kaydı oluşur | FR-25, FR-04 |

## Notlar

- TC-ELF testleri Elif'in `feature/replenishment` dalındadır; PR #4 birleştirildiğinde develop'a girecektir.
- TC-ARZ testlerinin gereksinim eşleştirmesi test açıklamalarına göre yapılmıştır; Arzu'nun onaylaması iyi olur. TC-ARZ-02 numaralı bir test bulunmamaktadır.
- Pelin'in `feature/inventory` dalında henüz test bulunmamaktadır (FR-12 – FR-17, NFR-02, NFR-05).
