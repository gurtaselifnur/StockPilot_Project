from django.db import transaction

from .exceptions import CountError
from .models import CountLine, StockCount


class CountService:
    """Sayım ve fark düzeltme iş kuralları (FR-22 ... FR-26).

    Durum kuralları CountLine ve durum sınıflarındadır (State deseni).
    Onayı yalnızca Yönetici'nin yapabilmesi ekranda Arzu'nun yetki kontrolüyle sağlanır.
    """

    def __init__(self, stock_service):
        self.stock = stock_service

    def start_count(self, products, user=None):
        """FR-22: Seçilen ürünler için sayım başlatır; kayıtlı miktarlar o anki hâliyle saklanır."""
        if not products:
            raise CountError("Sayım için en az bir ürün seçilmelidir.")
        with transaction.atomic():
            stock_count = StockCount.objects.create(started_by=user)
            for product in products:
                CountLine.objects.create(
                    stock_count=stock_count,
                    product=product,
                    recorded_quantity=self.stock.get_balance(product).on_hand,
                )
        return stock_count

    def enter_count(self, line, counted_quantity):
        """FR-22: Sayılan miktar girilir, fark hesaplanır."""
        if counted_quantity is None or counted_quantity < 0:
            raise CountError("Sayılan miktar sıfır veya daha büyük olmalıdır.")
        line.enter_count(counted_quantity)
        line.save()

    def request_recount(self, line):
        """FR-23: Yeniden sayım ister."""
        line.request_recount()
        line.save()

    def propose_adjustment(self, line, reason, explanation="", user=None):
        """FR-24: Neden seçilmeden düzeltme önerilemez."""
        valid_reasons = [code for code, label in CountLine.REASON_CHOICES]
        if reason not in valid_reasons:
            raise CountError("Düzeltme nedeni seçilmelidir.")
        explanation = (explanation or "").strip()
        if reason == "other" and not explanation:
            raise CountError("'Diğer' nedeni için açıklama yazılmalıdır.")
        line.propose(reason, explanation, user)
        line.save()

    def approve(self, line, user=None):
        """FR-25: Onaylanan fark stoğa yansır."""
        with transaction.atomic():
            line.approve(user, self.stock)
            line.save()

    def reject(self, line, user=None):
        """FR-25: Reddedilen fark stoğu değiştirmez."""
        line.reject(user)
        line.save()

    def adjustment_history(self):
        """FR-26: Düzeltme geçmişi (önerilmiş, onaylanmış ve reddedilmiş farklar)."""
        return CountLine.objects.exclude(status="counting")