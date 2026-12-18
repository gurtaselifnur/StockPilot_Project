from .exceptions import NotEnoughStockError, StockError
from .models import StockMovement


class Movement:
    """Tüm hareket türlerinin ana sınıfı."""

    movement_type = ""  # alt sınıflar kendi türünü yazar ("receipt", "issue"...)

    def __init__(self, product, quantity, user=None, note=""):
        self.product = product
        self.quantity = quantity
        self.user = user
        self.note = note

    def validate(self, balance):
        # Ortak kontrol: miktar pozitif olmalı
        if self.quantity <= 0:
            raise StockError("Miktar sıfırdan büyük olmalıdır.")

    def change(self):
        """Eldeki miktara etkisi: giriş +, çıkış -"""
        return 0

    def create_record(self):
        # Veritabanına yazılacak kaydı hazırlar (henüz kaydetmez)
        return StockMovement(
            movement_type=self.movement_type,
            product=self.product,
            quantity=self.change(),
            user=self.user,
            note=self.note,
        )

    def after_save(self):
        # Kayıttan sonra ek iş gerekirse alt sınıf doldurur (ör. transfer)
        pass


class ReceiptMovement(Movement):
    """Mal kabul (FR-12)"""

    movement_type = "receipt"

    def __init__(self, product, quantity, receipt_no, receipt_quantity, user=None, note=""):
        super().__init__(product, quantity, user, note)  # ortak bilgileri ana sınıf kaydeder
        self.receipt_no = receipt_no
        self.receipt_quantity = receipt_quantity

    def validate(self, balance):
        super().validate(balance)  # önce ana sınıfın kontrolü
        if not self.receipt_no:
            raise StockError("Fiş numarası zorunludur.")
        # Fiş ile sayılan miktar farklıysa açıklama zorunlu
        if self.receipt_quantity != self.quantity and not self.note:
            raise StockError("Fişteki miktar ile sayılan miktar farklı. Açıklama yazın.")

    def change(self):
        return self.quantity  # stoğa sayılan miktar eklenir

    def create_record(self):
        record = super().create_record()  # ortak alanlar dolu gelir
        record.receipt_no = self.receipt_no
        record.receipt_quantity = self.receipt_quantity
        record.supplier = self.product.default_supplier
        return record


class IssueMovement(Movement):
    """Çıkış (FR-13, FR-16)"""

    movement_type = "issue"

    def __init__(self, product, quantity, issue_type, user=None, note=""):
        super().__init__(product, quantity, user, note)
        self.issue_type = issue_type

    def validate(self, balance):
        super().validate(balance)
        if self.issue_type not in ["wholesale", "retail", "sample", "damage", "return"]:
            raise StockError("Geçerli bir çıkış türü seçin.")
        # Ayrılmış stok satılamaz; sadece kullanılabilir miktardan çıkış yapılır
        if self.quantity > balance.available():
            raise NotEnoughStockError("Kullanılabilir stok yetersiz.")

    def change(self):
        return -self.quantity  # stoktan düşer

    def create_record(self):
        record = super().create_record()
        record.issue_type = self.issue_type
        return record


class TransferMovement(Movement):
    """Transfer (FR-14): ürünün yerini değiştirir, miktar değişmez."""

    movement_type = "transfer"

    def __init__(self, product, to_location, user=None, note=""):
        super().__init__(product, 0, user, note)  # miktar 0, çünkü stok değişmiyor
        self.from_location = product.location
        self.to_location = to_location

    def validate(self, balance):
        # super() çağrılmıyor: miktar 0 olduğu için "pozitif miktar" kontrolü burada geçerli değil
        if self.to_location == self.from_location:
            raise StockError("Ürün zaten bu lokasyonda.")

    def create_record(self):
        record = super().create_record()
        record.from_location = self.from_location
        record.to_location = self.to_location
        return record

    def after_save(self):
        # Kayıt yazıldıktan sonra ürünün lokasyonunu güncelle
        self.product.location = self.to_location
        self.product.save()


class AdjustmentMovement(Movement):
    """Sayım farkı düzeltmesi. quantity = fark (+ veya -)"""

    movement_type = "adjustment"

    def __init__(self, product, difference, reason, user=None):
        super().__init__(product, difference, user, "Neden: " + reason)  # neden açıklamaya yazılır
        self.reason = reason

    def validate(self, balance):
        # super() çağrılmıyor: fark eksi de olabilir
        if self.quantity == 0:
            raise StockError("Fark sıfır olamaz.")
        if not self.reason:
            raise StockError("Düzeltme nedeni zorunludur.")

    def change(self):
        return self.quantity


class ReversalMovement(Movement):
    """Ters kayıt (NFR-05): hatalı hareketi silmeden tersini yazar."""

    movement_type = "reversal"

    def __init__(self, original, user=None, note=""):
        # Ürün ve miktar hatalı olan orijinal kayıttan alınır
        super().__init__(original.product, original.quantity, user, note)

    def validate(self, balance):
        if not self.note:
            raise StockError("Ters kayıt için açıklama zorunludur.")

    def change(self):
        return -self.quantity  # orijinalin tersi: +5 ise -5, -5 ise +5


class MovementFactory:
    """Factory deseni: türün adına göre doğru sınıftan nesne üretir."""

    # Tür adı → sınıf. Yeni tür eklemek için buraya bir satır eklemek yeterli.
    types = {
        "receipt": ReceiptMovement,
        "issue": IssueMovement,
        "transfer": TransferMovement,
        "adjustment": AdjustmentMovement,
        "reversal": ReversalMovement,
    }

    @staticmethod
    def create(movement_type, **data):
        if movement_type not in MovementFactory.types:
            raise StockError("Bilinmeyen hareket türü.")
        # Sözlükten sınıfı bul ve gelen bilgilerle nesne oluştur
        return MovementFactory.types[movement_type](**data)

    