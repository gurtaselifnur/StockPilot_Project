"""
Sayım ve fark düzeltme iş kuralları (FR-22 ... FR-26).

Durum geçişleri states.py dosyasındaki durum nesnelerine devredilir (State deseni).
Rol kontrolü (onayı yalnızca Yönetici yapar) görünüm katmanında Arzu'nun
yetki altyapısıyla yapılır; bu sınıf yalnızca iş kurallarını uygular.
"""
from django.utils import timezone

from counts.repositories import CountRepository
from counts.states import CountError, CountLineStatus, state_of
from counts.stock_gateway import AdjustmentStockGateway


class AdjustmentReason:
    SAMPLE = "SAMPLE"
    ENTRY_ERROR = "ENTRY_ERROR"
    LOSS = "LOSS"
    DAMAGE = "DAMAGE"
    OTHER = "OTHER"

    LABELS = {
        SAMPLE: "Numune",
        ENTRY_ERROR: "Giriş hatası",
        LOSS: "Kayıp",
        DAMAGE: "Hasar",
        OTHER: "Diğer",
    }


class CountService:

    def __init__(self, stock: AdjustmentStockGateway, repository: CountRepository):
        self._stock = stock
        self._repository = repository

    def start_count(self, product_ids, user=None):
        """FR-22: Seçili ürünler için sayım başlatır; her ürünün kayıtlı miktarını o anki hâliyle saklar."""
        if not product_ids:
            raise CountError("Sayım için en az bir ürün seçilmelidir.")

        session = self._repository.create_session(started_by=user, started_at=timezone.now())
        for product_id in product_ids:
            self._repository.create_line(
                session_id=session.id,
                product_id=product_id,
                recorded_quantity=self._stock.get_on_hand(product_id),
                counted_quantity=None,
                difference=None,
                reason=None,
                explanation="",
                status=CountLineStatus.COUNTING,
                proposed_by=None,
                decided_by=None,
                decided_at=None,
            )
        return session

    def enter_count(self, line_id, counted_quantity):
        """FR-22: Sayılan miktarı girer; fark otomatik hesaplanır."""
        if counted_quantity is None or counted_quantity < 0:
            raise CountError("Sayılan miktar sıfır veya daha büyük olmalıdır.")
        line = self._get_line(line_id)
        state_of(line).enter_count(line, counted_quantity)
        self._repository.save_line(line)
        return line

    def request_recount(self, line_id):
        """FR-23: Fark çıkan ürün için yeniden sayım ister."""
        line = self._get_line(line_id)
        state_of(line).request_recount(line)
        self._repository.save_line(line)
        return line

    def propose_adjustment(self, line_id, reason, explanation="", user=None):
        """FR-24: Neden seçilmeden düzeltme önerisi kaydedilemez."""
        if reason not in AdjustmentReason.LABELS:
            raise CountError("Düzeltme nedeni seçilmelidir.")
        explanation = (explanation or "").strip()
        if reason == AdjustmentReason.OTHER and not explanation:
            raise CountError("'Diğer' nedeni için açıklama yazılmalıdır.")

        line = self._get_line(line_id)
        state_of(line).propose(line, reason, explanation)
        line.proposed_by = user
        self._repository.save_line(line)
        return line

    def approve(self, line_id, user=None):
        """FR-25: Onaylanan fark stoğa yansır."""
        line = self._get_line(line_id)
        state_of(line).approve(line, user, self._stock)
        self._repository.save_line(line)
        return line

    def reject(self, line_id, user=None):
        """FR-25: Reddedilen fark stoğu değiştirmez."""
        line = self._get_line(line_id)
        state_of(line).reject(line, user)
        self._repository.save_line(line)
        return line

    def adjustment_history(self):
        """FR-26: Düzeltme geçmişi."""
        return self._repository.list_adjustments()

    def _get_line(self, line_id):
        line = self._repository.get_line(line_id)
        if line is None:
            raise CountError("Sayım kaydı bulunamadı.")
        return line