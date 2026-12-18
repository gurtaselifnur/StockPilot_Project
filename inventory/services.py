from django.db import transaction
from django.db.models import F

from .events import StockChangedEvent, stock_events
from .exceptions import ConcurrencyError, NotEnoughStockError
from .models import StockBalance, StockMovement
from .movements import MovementFactory


class StockService:
    """Stoğu değiştiren tek yer (FR-15)."""

    def get_balance(self, product):
        # Ürünün bakiyesi yoksa 0 ile oluştur
        balance, created = StockBalance.objects.get_or_create(product=product)
        return balance

    def get_history(self, product):
        return StockMovement.objects.filter(product=product)

    def run(self, movement_type, **data):
        """Tüm stok hareketleri buradan geçer.
        Örnek: service.run("issue", product=p, quantity=3, issue_type="retail", user=u)"""

        movement = MovementFactory.create(movement_type, **data)  # Factory doğru nesneyi üretir

        with transaction.atomic():  # ya hepsi olur ya hiçbiri
            balance = self.get_balance(movement.product)
            movement.validate(balance)  # her tür kendi kuralını kontrol eder

            new_on_hand = balance.on_hand + movement.change()
            if new_on_hand < balance.reserved:
                raise NotEnoughStockError("Stok yetersiz.")

            self.save_balance(balance, new_on_hand, balance.reserved)
            record = movement.create_record()
            record.save()
            movement.after_save()

            # Abonelere "stok değişti" haberi gönder
            stock_events.publish(StockChangedEvent(
                movement.product, movement_type, balance.on_hand, balance.reserved, movement.user))
        return record

    def change_reserved(self, product, amount, user=None):
        """Rezervasyon (reservations modülü kullanır): ayırmak için +, serbest bırakmak için - miktar."""
        with transaction.atomic():
            balance = self.get_balance(product)
            new_reserved = balance.reserved + amount
            if new_reserved < 0 or new_reserved > balance.on_hand:
                raise NotEnoughStockError("Kullanılabilir stok yetersiz.")

            self.save_balance(balance, balance.on_hand, new_reserved)
            stock_events.publish(StockChangedEvent(
                product, "reservation", balance.on_hand, balance.reserved, user))

    def save_balance(self, balance, on_hand, reserved):
        # İyimser kilit (FR-17): sadece okuduğumuz version hâlâ aynıysa güncelle
        updated = StockBalance.objects.filter(id=balance.id, version=balance.version).update(
            on_hand=on_hand, reserved=reserved, version=F("version") + 1)

        if updated == 0:  # arada başka bir işlem bakiyeyi değiştirmiş
            raise ConcurrencyError("Aynı anda başka bir işlem yapıldı. Tekrar deneyin.")

        balance.on_hand = on_hand
        balance.reserved = reserved
        balance.version += 1


