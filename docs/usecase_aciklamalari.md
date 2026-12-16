# Use Case Açıklamaları

Bu bölüm gereksinim dokümanına eklenecektir. Use case'ler `diagrams/kullanim_durumlari_usecase.png` diyagramıyla aynı sıradadır.
Her use case için başlık, aktör, ilgili gereksinimler, ön koşul, ana akış (senaryo) ve alternatif akışlar (uzantılar) verilmiştir.

**Aktörler:** Depo Personeli, Satın Alma Sorumlusu, Yönetici. Yönetici diğer iki aktörün tüm işlemlerini de yapabilir (FR-02).
Görüşülen işletmede tüm roller tek kişidedir (B-01); sistem bir kullanıcıya birden fazla rol atanmasına izin verir.

**Tüm use case'ler için ortak ön koşul:** Kullanıcı sisteme giriş yapmıştır (UC-01) ve işlemi yapmaya yetkili bir role sahiptir (FR-03).
Yetkisiz bir kullanıcı ilgili ekranı açmaya çalışırsa sistem erişimi reddeder.

| No | Use case | Aktör | Gereksinimler |
|---|---|---|---|
| UC-01 | Giriş yap | Tüm aktörler | FR-01, FR-02, FR-03 |
| UC-02 | Ürün ve lokasyon ara (barkodla ürün bul) | Depo Personeli | FR-07, FR-08, NFR-01 |
| UC-03 | Mal kabul kaydet | Depo Personeli | FR-12, FR-15, FR-17 |
| UC-04 | Çıkış kaydet (stoğu tutan rezervasyonları göster) | Depo Personeli | FR-13, FR-16, FR-21 |
| UC-05 | Transfer yap | Depo Personeli | FR-14 |
| UC-06 | Rezervasyon oluştur | Depo Personeli | FR-18, FR-19 |
| UC-07 | Rezervasyonu teslim et / iptal et | Depo Personeli | FR-20 |
| UC-08 | Sayım yap | Depo Personeli | FR-22, FR-23 |
| UC-09 | Düzeltme öner | Depo Personeli | FR-24 |
| UC-10 | Farkı onayla / reddet | Yönetici | FR-25, FR-04 |
| UC-11 | Düzeltme geçmişi ve raporları görüntüle | Yönetici | FR-26, FR-04 |
| UC-12 | Kullanıcı ve rol yönet | Yönetici | FR-05 |
| UC-13 | Ürün, lokasyon ve tedarikçi tanımla | Satın Alma Sorumlusu | FR-06, FR-09, FR-10 |
| UC-14 | Minimum seviye ve termin süresi tanımla | Satın Alma Sorumlusu | FR-10, FR-11 |
| UC-15 | Sipariş önerilerini incele | Satın Alma Sorumlusu | FR-27, FR-28, FR-29 |
| UC-16 | Satın alma talebine çevir | Satın Alma Sorumlusu | FR-30 |
| UC-17 | Talep durumunu güncelle | Satın Alma Sorumlusu | FR-30, FR-31 |

---

## UC-01 Giriş yap

- **Aktör:** Depo Personeli, Satın Alma Sorumlusu, Yönetici
- **Gereksinimler:** FR-01, FR-02, FR-03
- **Ön koşul:** Kullanıcının sistemde bir hesabı ve en az bir rolü vardır.

**Ana akış**
1. Kullanıcı giriş sayfasını açar.
2. Kullanıcı adını ve şifresini girer.
3. Sistem bilgileri doğrular.
4. Sistem ana sayfayı açar ve menüde yalnızca kullanıcının rolüne uygun işlemleri gösterir.

**Alternatif akışlar**
- 3a. Kullanıcı adı veya şifre hatalıdır: Sistem hata mesajı gösterir, giriş sayfasında kalınır.
- 4a. Kullanıcı yetkisi olmayan bir sayfayı adres çubuğundan açmaya çalışır: Sistem erişimi reddeder.

---

## UC-02 Ürün ve lokasyon ara

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-07, FR-08, NFR-01
- **Ön koşul:** Ortak ön koşul.

**Ana akış**
1. Kullanıcı ürün listesi ekranını açar.
2. Stok kodu, model adı, renk veya kategori ile arama yapar.
3. Sistem eşleşen ürünleri lokasyonlarıyla (dolap / çekmece) birlikte listeler.
4. Kullanıcı bir ürünü seçer; sistem ürün detayını gösterir.

**Alternatif akışlar**
- 2a. **Barkodla ürün bul («extend»):** Kullanıcı stok kodunu barkod okuyucuyla okutur veya elle yazar; sistem doğrudan o ürünün detay sayfasını açar.
- 2a1. Okutulan stok kodlu ürün yoktur: Sistem "ürün bulunamadı" mesajı gösterir.
- 3a. Aramaya uyan ürün yoktur: Sistem boş liste gösterir.

---

## UC-03 Mal kabul kaydet

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-12, FR-15, FR-17
- **Ön koşul:** Ortak ön koşul; ürün ve tedarikçisi tanımlıdır.

**Ana akış**
1. Kullanıcı mal kabul ekranını açar ve ürünü seçer (veya okutur).
2. Fiş numarasını, fişteki miktarı ve fiilen sayılan miktarı girer.
3. Sistem girdileri doğrular.
4. Sistem sayılan miktarı stoğa ekler, hareket kaydını kullanıcı ve tarih bilgisiyle oluşturur.

**Alternatif akışlar**
- 3a. Fiş numarası boştur veya miktar sıfır/negatiftir: Sistem hata gösterir, kayıt yapılmaz.
- 3b. Fişteki miktar sayılan miktardan farklıdır ve açıklama yazılmamıştır: Sistem açıklama ister.
- 4a. Aynı anda başka bir kullanıcı aynı ürünün stoğunu değiştirmiştir: Sistem işlemi geri alır ve "tekrar deneyin" mesajı gösterir.

---

## UC-04 Çıkış kaydet

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-13, FR-16, FR-21
- **Ön koşul:** Ortak ön koşul; ürün tanımlıdır.

**Ana akış**
1. Kullanıcı çıkış ekranını açar ve ürünü seçer (veya okutur).
2. Miktarı ve çıkış türünü seçer: toptan satış, perakende satış, numune, fire/hasar, üreticiye iade.
3. Sistem miktarın kullanılabilir miktarı aşmadığını kontrol eder.
4. Sistem stoğu düşer ve hareket kaydını oluşturur.

**Alternatif akışlar**
- 3a. **Stoğu tutan rezervasyonları göster («extend»):** İstenen miktar kullanılabilir miktardan fazladır ve stoğun bir kısmı rezerve edilmiştir. Sistem çıkışı reddeder ve stoğu tutan aktif rezervasyonları (müşteri, miktar, teslim tarihi) gösterir.
- 3b. Miktar sıfır/negatiftir veya çıkış türü seçilmemiştir: Sistem hata gösterir.

---

## UC-05 Transfer yap

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-14
- **Ön koşul:** Ortak ön koşul; hedef lokasyon tanımlıdır.

**Ana akış**
1. Kullanıcı ürünü seçer.
2. Hedef lokasyonu (dolap / çekmece) seçer.
3. Sistem ürünün lokasyonunu günceller ve transfer kaydını oluşturur. Stok miktarı değişmez.

**Alternatif akışlar**
- 2a. Hedef lokasyon ürünün mevcut lokasyonuyla aynıdır: Sistem hata gösterir.

---

## UC-06 Rezervasyon oluştur

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-18, FR-19
- **Ön koşul:** Ortak ön koşul; ürün tanımlıdır.

**Ana akış**
1. Kullanıcı rezervasyon ekranında "Yeni rezervasyon" seçer.
2. Müşteri (firma) adını, ürünü, miktarı ve teslim tarihini girer; varsa kapora alındığını ve notu işaretler.
3. Sistem girdileri doğrular ve kullanılabilir miktarın yettiğini kontrol eder.
4. Sistem rezervasyonu "Aktif" durumunda kaydeder ve ürünün ayrılmış miktarını artırır.
5. Ürün detayında eldeki miktar değişmez; ayrılmış miktar artar, kullanılabilir miktar azalır.

**Alternatif akışlar**
- 3a. Müşteri adı boştur, miktar sıfır/negatiftir veya teslim tarihi girilmemiştir: Sistem hata gösterir, rezervasyon oluşmaz.
- 3b. Kullanılabilir miktar yetersizdir: Sistem "kullanılabilir stok yetersiz" mesajı gösterir, rezervasyon oluşmaz (B-10).

---

## UC-07 Rezervasyonu teslim et / iptal et

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-20
- **Ön koşul:** Ortak ön koşul; rezervasyon "Aktif" durumdadır.

**Ana akış (teslim)**
1. Kullanıcı rezervasyon listesinden bir rezervasyonu seçer ve "Teslim et" der.
2. Sistem tek bir işlem içinde ayrılmış miktarı serbest bırakır ve aynı miktar için toptan satış çıkışı kaydeder.
3. Sistem rezervasyonun durumunu "Teslim edildi" yapar.

**Alternatif akışlar**
- 1a. **İptal:** Kullanıcı "İptal et" der. Sistem ayrılmış miktarı serbest bırakır ve durumu "İptal" yapar. Eldeki miktar değişmez.
- 1b. Rezervasyon zaten teslim edilmiş veya iptal edilmiştir: Sistem işlemi reddeder.
- 2a. Stok işlemi sırasında bir hata olur: Sistem tüm adımları geri alır; rezervasyon "Aktif" kalır.

---

## UC-08 Sayım yap

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-22, FR-23
- **Ön koşul:** Ortak ön koşul.

**Ana akış**
1. Kullanıcı sayım ekranında tüm ürünleri, seçili ürünleri veya bir lokasyonu seçerek sayım başlatır.
2. Sistem her ürün için bir sayım satırı açar ve o anki kayıtlı miktarı saklar. Satırlar "Sayımda" durumundadır.
3. Kullanıcı her ürün için fiilen saydığı miktarı girer.
4. Sistem farkı (sayılan − kayıtlı) otomatik hesaplar ve gösterir.

**Alternatif akışlar**
- 1a. Hiç ürün seçilmemiştir: Sistem hata gösterir.
- 3a. Girilen miktar negatiftir: Sistem hata gösterir.
- 4a. **Yeniden sayım:** Fark çıkan bir ürün için kullanıcı yeniden sayım ister. Sistem girilen miktarı siler; ürün tekrar sayılır ve 3. adıma dönülür.
- 4b. Fark sıfırdır: Düzeltme gerekmez, use case biter.

---

## UC-09 Düzeltme öner

- **Aktör:** Depo Personeli
- **Gereksinimler:** FR-24
- **Ön koşul:** Sayım satırı "Sayımda" durumundadır ve sıfırdan farklı bir fark vardır.

**Ana akış**
1. Kullanıcı fark çıkan satır için "Düzeltme öner" seçer.
2. Bir neden seçer: numune, giriş hatası, kayıp, hasar veya diğer. İsterse açıklama yazar.
3. Sistem nedenin seçildiğini kontrol eder.
4. Sistem satırı "Bekliyor" durumuna geçirir. Stok henüz değişmez.

**Alternatif akışlar**
- 3a. Neden seçilmemiştir: Sistem hata gösterir, öneri kaydedilmez (B-13).
- 3b. "Diğer" nedeni seçilmiş ama açıklama yazılmamıştır: Sistem açıklama ister.
- 1a. Satır zaten "Bekliyor", "Onaylandı" veya "Reddedildi" durumundadır: Sistem işlemi reddeder.

---

## UC-10 Farkı onayla / reddet

- **Aktör:** Yönetici
- **Gereksinimler:** FR-25, FR-04
- **Ön koşul:** Kullanıcı Yönetici rolündedir; en az bir satır "Bekliyor" durumundadır.

**Ana akış (onay)**
1. Yönetici onay bekleyen farklar ekranını açar.
2. Sistem her satır için ürünü, kayıtlı ve sayılan miktarı, farkı, nedeni ve öneren kişiyi gösterir.
3. Yönetici bir satırı onaylar.
4. Sistem farkı (+ veya −) stoğa uygular, satırı "Onaylandı" durumuna geçirir ve onaylayan kişi ile tarihi kaydeder.
5. Stok değişikliği denetim kaydına yazılır.

**Alternatif akışlar**
- 3a. **Ret:** Yönetici satırı reddeder. Sistem satırı "Reddedildi" durumuna geçirir; stok değişmez.
- 3b. Satır zaten onaylanmış veya reddedilmiştir: Sistem işlemi reddeder; fark ikinci kez stoğa yansımaz.
- 4a. Düzeltme sonrası eldeki miktar ayrılmış miktarın altına düşecektir: Sistem onayı reddeder ve stok yetersizliği mesajı gösterir.
- 1a. Kullanıcı Yönetici değildir: Sistem ekrana erişimi reddeder.

---

## UC-11 Düzeltme geçmişi ve raporları görüntüle

- **Aktör:** Yönetici
- **Gereksinimler:** FR-26, FR-04
- **Ön koşul:** Kullanıcı Yönetici rolündedir.

**Ana akış**
1. Yönetici düzeltme geçmişi ekranını açar.
2. Sistem önerilmiş, onaylanmış ve reddedilmiş tüm düzeltmeleri tarih, ürün, kayıtlı miktar, sayılan miktar, fark, neden, öneren ve onaylayan bilgisiyle listeler.
3. Yönetici isterse denetim kaydı ekranından stok değiştiren tüm işlemleri (kim, ne zaman, ne yaptı) görüntüler.

**Alternatif akışlar**
- 2a. Henüz hiç düzeltme yoktur: Sistem boş liste gösterir.

---

## UC-12 Kullanıcı ve rol yönet

- **Aktör:** Yönetici
- **Gereksinimler:** FR-05 (isteğe bağlı)
- **Ön koşul:** Kullanıcı Yönetici rolündedir.

**Ana akış**
1. Yönetici kullanıcı yönetimi ekranını açar.
2. Yeni kullanıcı ekler veya mevcut bir kullanıcıyı seçer.
3. Kullanıcıya bir veya daha fazla rol atar ya da kullanıcıyı pasifleştirir.
4. Sistem değişikliği kaydeder.

**Alternatif akışlar**
- 2a. Aynı kullanıcı adı zaten vardır: Sistem hata gösterir.

---

## UC-13 Ürün, lokasyon ve tedarikçi tanımla

- **Aktör:** Satın Alma Sorumlusu
- **Gereksinimler:** FR-06, FR-09, FR-10
- **Ön koşul:** Ortak ön koşul.

**Ana akış**
1. Kullanıcı ürün, lokasyon veya tedarikçi ekranını açar.
2. Yeni kayıt ekler ya da mevcut bir kaydı düzenler (ürün için stok kodu, model adı, renk, kategori, birim, varsayılan tedarikçi ve lokasyon; lokasyon için dolap ve çekmece; tedarikçi için ad, iletişim bilgisi ve termin süresi).
3. Sistem girdileri doğrular ve kaydeder.

**Alternatif akışlar**
- 3a. Aynı stok kodlu bir ürün zaten vardır: Sistem hata gösterir.
- 3b. Aynı dolap ve çekmece zaten tanımlıdır: Sistem hata gösterir.
- 3c. Zorunlu bir alan boştur: Sistem hata gösterir.

---

## UC-14 Minimum seviye ve termin süresi tanımla

- **Aktör:** Satın Alma Sorumlusu
- **Gereksinimler:** FR-10, FR-11
- **Ön koşul:** Ürün ve tedarikçi tanımlıdır.

**Ana akış**
1. Kullanıcı ürün düzenleme ekranında minimum stok seviyesini girer.
2. Tedarikçi düzenleme ekranında termin süresini (iş günü) girer.
3. Sistem değerleri kaydeder; sipariş önerileri bu değerlere göre hesaplanır.

**Alternatif akışlar**
- 1a. Minimum seviye 0 bırakılır: Ürün sipariş önerisi için izlenmez.
- 2a. Termin süresi 1'den küçüktür: Sistem hata gösterir.

---

## UC-15 Sipariş önerilerini incele

- **Aktör:** Satın Alma Sorumlusu
- **Gereksinimler:** FR-27, FR-28, FR-29
- **Ön koşul:** Ortak ön koşul.

**Ana akış**
1. Bir ürünün kullanılabilir miktarı minimum seviyenin altına düştüğünde sistem otomatik olarak sipariş önerisi oluşturur.
2. Önerilen miktar şöyle hesaplanır: minimum seviye + (günlük ortalama çıkış × termin süresi) − kullanılabilir miktar.
3. Kullanıcı sipariş önerileri ekranını açar.
4. Sistem açık önerileri tedarikçiye göre gruplayarak listeler.

**Alternatif akışlar**
- 1a. Ürün için zaten açık bir öneri vardır veya ürün taslak/gönderilmiş bir talepte yer almaktadır: Yeni öneri oluşmaz.
- 4a. Açık öneri yoktur: Sistem boş liste gösterir.

---

## UC-16 Satın alma talebine çevir

- **Aktör:** Satın Alma Sorumlusu
- **Gereksinimler:** FR-30
- **Ön koşul:** En az bir açık sipariş önerisi vardır.

**Ana akış**
1. Kullanıcı aynı tedarikçiye ait bir veya birden fazla öneriyi seçer.
2. İsterse önerilen miktarları değiştirir.
3. Sistem miktarları ve tedarikçiyi kontrol eder.
4. Sistem "Taslak" durumunda bir satın alma talebi oluşturur ve önerileri "Talebe çevrildi" durumuna geçirir.

**Alternatif akışlar**
- 1a. Hiç öneri seçilmemiştir: Sistem hata gösterir.
- 3a. Seçilen öneriler farklı tedarikçilere aittir: Sistem hata gösterir, talep oluşmaz.
- 3b. Bir miktar 1'den küçüktür veya sayı değildir: Sistem hata gösterir, hiçbir kayıt oluşmaz.

---

## UC-17 Talep durumunu güncelle

- **Aktör:** Satın Alma Sorumlusu
- **Gereksinimler:** FR-30, FR-31 (isteğe bağlı)
- **Ön koşul:** Bir satın alma talebi vardır.

**Ana akış**
1. Kullanıcı satın alma talepleri ekranından bir talep seçer.
2. Talebin durumunu günceller: Taslak → Gönderildi → Teslim alındı.
3. Sistem geçişin izinli olduğunu kontrol eder ve yeni durumu kaydeder.

**Alternatif akışlar**
- 2a. Kullanıcı talebi iptal eder: Taslak veya Gönderildi durumundaki talep "İptal" olur.
- 3a. İzin verilmeyen bir geçiş yapılmak istenir (örneğin teslim alınmış talebi iptal etmek): Sistem hata gösterir.
- 3b. (İsteğe bağlı, FR-31) Talep "Teslim alındı" olduğunda mal kabul ekranı talepteki miktarlarla önceden doldurulmuş olarak açılır.

---

## Netleştirilmesi gereken noktalar

- Rol tablosunda rezervasyon işlemleri (UC-06, UC-07) hiçbir role atanmamıştır. Bu belgede **Depo Personeli**'ne verilmiştir.
- Ürün ve lokasyon tanımlama (UC-13) rol tablosunda açıkça yer almamaktadır. Bu belgede **Satın Alma Sorumlusu**'na verilmiştir.
- Kısmi teslim (rezervasyonun bir kısmının teslim edilmesi) desteklenmemektedir; rezervasyon tek seferde teslim edilir.
