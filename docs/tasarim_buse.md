# Tasarım Dokümanı Katkısı – Buse

Bu metin tasarım dokümanında Buse'nin bölümüdür: State deseni açıklaması ve SOLID örneği.
Sevde tasarım dokümanını birleştirirken bu içeriği kullanır.

## State Deseni: Sayım Farkı Onayı

**Sorumlu:** Buse · **Gereksinimler:** FR-23, FR-24, FR-25 · **Kod:** `counts/states.py`, `counts/services.py`

### Problem

Sayımda bulunan her fark kaydı yaşam döngüsü boyunca dört durumdan geçer: **Sayımda, Bekliyor, Onaylandı, Reddedildi.** Her durumda izin verilen işlemler farklıdır:

- Sayılan miktar girişi, yeniden sayım ve düzeltme önerisi yalnızca *Sayımda* durumunda yapılabilir.
- Onay ve ret yalnızca *Bekliyor* durumunda yapılabilir.
- *Onaylandı* ve *Reddedildi* son durumlardır; hiçbir işleme izin vermezler.

Desen kullanılmasaydı her servis metodunda `if durum == ... elif ...` zinciri yazmak gerekirdi. Bu durumda kurallar birçok metoda dağılır, yeni bir durum eklemek tüm metotları değiştirmeyi gerektirir ve unutulan tek bir kontrol, onaylanmış bir farkın stoğa ikinci kez yansıması gibi ciddi bir hataya yol açar.

### Neden State deseni?

State deseni, bir nesnenin davranışı iç durumuna göre değiştiğinde ve durumlar arasındaki geçişler belirli kurallara bağlı olduğunda kullanılır. Her durumun kuralları kendi sınıfında toplanır.

Strategy deseni de değerlendirildi. Ancak Strategy'de davranış dışarıdan seçilir ve seçilen algoritmalar birbirinden bağımsızdır. Burada ise davranışı kaydın kendi durumu belirliyor ve durumlar birbirine geçiyor. Bu nedenle State deseni daha uygun bulundu.

### Hangi sınıflarda?

| Sınıf | Rolü |
|---|---|
| `CountLineState` | Ortak durum sınıfı. Tüm işlemler varsayılan olarak hata (`CountError`) fırlatır. |
| `CountingState` | *Sayımda*: sayılan miktar girişi, yeniden sayım, düzeltme önerisi |
| `PendingState` | *Bekliyor*: onay (farkı stoğa uygular) ve ret |
| `ApprovedState`, `RejectedState` | Son durumlar. Hiçbir metodu ezmedikleri için tüm işlemleri reddederler. |
| `state_of(line)` | Kaydın durum alanına karşılık gelen durum nesnesini döndürür. |
| `CountService` | Bağlam (Context) rolü. Her işlemi `state_of(line)` ile durum nesnesine devreder ve sonucu kaydeder. |

**Tasarım kararı:** Klasik State deseninde bağlam nesnesi durum nesnesine bir referans tutar. Bizim projemizde durum veritabanında bir alan (`status`) olarak saklandığı için durum nesnesi her işlemde bu alandan bulunuyor. Durum sınıfları kendi içinde veri tutmadığından her birinden tek bir nesne oluşturulup tüm kayıtlarda ortak kullanılıyor.

Durum geçişleri `diagrams/fark_durumlari_state.png` diyagramında gösterilmiştir.

![Sayım farkı durumları](diagrams/fark_durumlari_state.png)

### Ne kazandırdı?

- **Kurallar yapı gereği sağlanıyor.** "Onaylanmış fark tekrar onaylanamaz" ve "reddedilen fark stoğu değiştirmez" kuralları için hiçbir yerde ayrı bir `if` yazılmadı. `ApprovedState` ve `RejectedState` onay metodunu ezmediği için bu işlemler kendiliğinden reddediliyor.
- **Genişletmesi kolay.** Yeni bir durum eklemek (örneğin "Yeniden sayım istendi") için yeni bir sınıf yazıp bir satır eklemek yeterli. `CountService` değişmiyor. Bu, SOLID'in Open/Closed prensibine de uyuyor.
- **Test edilebilir.** Her durumun davranışı ayrı ayrı test edildi (TC-BUS-07 ile TC-BUS-10 arası).
- **Kod ile diyagram örtüşüyor.** State diyagramındaki her kutu bir sınıfa, her ok bir metoda karşılık geliyor.

## SOLID Örneği: Dependency Inversion

**Prensip:** Üst seviye modüller alt seviye modüllere değil, soyutlamalara bağlı olmalıdır.

**Uygulama:** `ReservationService` ve `CountService`, Pelin'in `StockService` sınıfını ya da Django'nun veritabanı katmanını doğrudan kullanmaz. Bunun yerine kendi tanımladıkları soyut arayüzlere bağlıdırlar:

```python
class ReservationService:
    def __init__(self, stock: ReservationStockGateway, repository: ReservationRepository):
        self._stock = stock
        self._repository = repository
```

`ReservationStockGateway` (`reservations/stock_gateway.py`) rezervasyon modülünün stok modülünden beklediği işlemleri tanımlar: `reserve`, `release`, `deliver`, `get_balance`. Gerçek uygulamada bu arayüzü Pelin'in servisine bağlanan bir sınıf, testlerde ise `FakeStockGateway` uygular.

**Kazanımlar:**

- Stok modülü henüz hazır değilken rezervasyon ve sayım modülleri geliştirilip test edilebildi.
- Testler veritabanı olmadan çalışıyor (11 testin tamamı saniyenin binde birinde tamamlanıyor).
- Stok modülünün iç yapısı değişirse yalnızca bağlantı sınıfı değişir, iş kuralları etkilenmez.

**Ek olarak (Interface Segregation):** Stok modülü için tek büyük bir arayüz yerine her modül için ayrı arayüz tanımlandı. Rezervasyon modülü yalnızca `ReservationStockGateway`'i (ayırma, serbest bırakma, teslim), sayım modülü yalnızca `AdjustmentStockGateway`'i (eldeki miktar, düzeltme uygulama) görür. Böylece hiçbir modül kullanmadığı metotlara bağımlı olmaz.
