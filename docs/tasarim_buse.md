# Tasarım Dokümanı Katkısı – Buse

Bu metin tasarım dokümanında Buse'nin bölümüdür: State deseni açıklaması ve SOLID örneği.
Sevde tasarım dokümanını birleştirirken bu içeriği kullanır.

## State Deseni: Sayım Farkı Onayı

**Sorumlu:** Buse · **Gereksinimler:** FR-23, FR-24, FR-25 · **Kod:** `counts/states.py`, `counts/models.py`

### Problem

Sayımda bulunan her fark kaydı (`CountLine`) dört durumdan geçer: **Sayımda, Bekliyor, Onaylandı, Reddedildi.** Her durumda izin verilen işlemler farklıdır:

- Sayılan miktar girişi, yeniden sayım ve düzeltme önerisi yalnızca *Sayımda* durumunda yapılabilir.
- Onay ve ret yalnızca *Bekliyor* durumunda yapılabilir.
- *Onaylandı* ve *Reddedildi* son durumlardır; hiçbir işleme izin vermezler.

Desen kullanılmasaydı her metotta `if status == "pending": ... elif status == "approved": ...` gibi koşul zincirleri yazmak gerekirdi. Kurallar birçok metoda dağılır, yeni bir durum eklemek bütün metotları değiştirmeyi gerektirir ve unutulan tek bir kontrol, onaylanmış bir farkın stoğa ikinci kez yansıması gibi ciddi bir hataya yol açar.

### Neden State deseni?

State deseni, bir nesnenin davranışı **iç durumuna göre** değiştiğinde kullanılır. Her durumun kuralları kendi sınıfında toplanır ve nesne, isteği o anki durum nesnesine devreder.

Derste Strategy deseniyle karşılaştırması yapıldığı gibi, iki desenin yapısı benzerdir ama amaçları farklıdır: Strategy, bir işi yapmanın birbirinin yerine geçebilen algoritmalarını kapsüller ve algoritma dışarıdan seçilir. State ise bir nesnenin farklı iç durumlarına bağlı davranışı kapsüller. Bizim problemimizde kullanıcı bir algoritma seçmez; davranışı kaydın kendi durumu belirler ve kayıt bir durumdan diğerine geçer. Bu nedenle State deseni seçildi.

### Hangi sınıflarda?

| Desendeki rol | Sınıf | Görevi |
|---|---|---|
| Context | `CountLine` (`counts/models.py`) | Her isteği (`approve`, `reject` vb.) o anki durum nesnesine devreder. |
| State | `CountLineState` (`counts/states.py`) | Tüm durumların ana sınıfı. Bütün işlemler varsayılan olarak hata (`CountError`) verir. |
| ConcreteState | `CountingState` | *Sayımda*: sayılan miktar girişi, yeniden sayım, düzeltme önerisi |
| ConcreteState | `PendingState` | *Bekliyor*: onay (farkı stok servisiyle stoğa uygular) ve ret |
| ConcreteState | `ApprovedState`, `RejectedState` | Son durumlar. Hiçbir metodu ezmedikleri için tüm işlemleri reddederler. |

`CountLine`, o anki durumunu veritabanında saklayabilmek için `status` alanında tutar. `get_state()` metodu bu alandan durum nesnesini oluşturur, `change_state()` metodu ise durum nesnelerinin bir sonraki duruma geçişi yapmak için çağırdığı metottur.

```python
# counts/models.py – Context isteği durum nesnesine devreder
def approve(self, user, stock_service):
    self.get_state().approve(self, user, stock_service)
```

Durum geçişleri `diagrams/fark_durumlari_state.png`, çalışma sırası `diagrams/sayim_onay_sequence.png` diyagramında gösterilmiştir.

![Sayım farkı durumları](diagrams/fark_durumlari_state.png)

### Ne kazandırdı?

- **Koşul zincirleri ortadan kalktı.** "Onaylanmış fark tekrar onaylanamaz" ve "reddedilen fark stoğu değiştirmez" kuralları için hiçbir yerde ayrı bir `if` yazılmadı. `ApprovedState` ve `RejectedState` onay metodunu ezmediği için bu işlemler kendiliğinden reddediliyor.
- **Genişletmesi kolay.** Yeni bir durum eklemek için yeni bir sınıf yazıp `STATES` sözlüğüne bir satır eklemek yeterli; `CountLine` ve `CountService` değişmiyor.
- **Test edilebilir.** Her durumun davranışı ayrı ayrı test edildi (TC-BUS-07 ile TC-BUS-11 arası).
- **Kod ile diyagram örtüşüyor.** State diyagramındaki her kutu bir sınıfa, her ok bir metoda karşılık geliyor.

## SOLID Örneği: Open/Closed Principle

**Prensip:** Bir modül genişletmeye açık, değiştirmeye kapalı olmalıdır. Yeni bir özellik mevcut kodu değiştirerek değil, yeni kod ekleyerek eklenmelidir.

**Uygulama:** Sayım farkı durumları `CountLineState` ana sınıfından türeyen ayrı sınıflardır. `CountLine` yalnızca bu ana sınıfın metotlarını çağırır; hangi somut durumla çalıştığını bilmez. Derste indirim örneğinde `DiscountManager` sınıfının somut indirim sınıfları yerine `BookDiscount` arayüzüne bağlanmasıyla aynı yapıdır.

Örneğin işletme ileride "Yeniden sayım istendi" diye ayrı bir durum isterse:

```python
class RecountRequestedState(CountLineState):
    status = "recount_requested"
    name = "Yeniden sayım istendi"

    def enter_count(self, line, counted_quantity):
        ...
```

yazılıp `STATES` sözlüğüne bir satır eklenir. `CountLine`, `CountService` ve mevcut durum sınıflarında hiçbir değişiklik yapılmaz.

**Ek olarak (Single Responsibility):** Her sınıfın tek bir görevi vardır. `CountService` girdileri doğrular ve kaydeder, durum sınıfları geçiş kurallarını uygular, stok değişikliğini yalnızca Pelin'in `StockService`'i yapar. Rezervasyon tarafında da durum değişikliği yalnızca `Reservation` modelinin kendi metotlarıyla (`mark_delivered`, `mark_cancelled`) yapılır; bu, derste anlatılan kapsülleme ilkesine uygundur.
