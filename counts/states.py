"""
State deseni: sayım satırının (CountLine) durumları (FR-23, FR-24, FR-25).

Her durum, o durumdayken hangi işlemlere izin verildiğini kendisi bilir.

    Sayımda  --düzeltme öner-->  Bekliyor
    Bekliyor --onayla-->         Onaylandı   (fark stoğa yansır)
    Bekliyor --reddet-->         Reddedildi  (stok değişmez)
"""
from django.utils import timezone

from .exceptions import CountError


class CountLineState:
    """Tüm durumların ana sınıfı. Varsayılan davranış: işleme izin verme."""

    status = ""  # veritabanında saklanan ad
    name = ""    # ekranda gösterilen ad

    def enter_count(self, line, counted_quantity):
        self.not_allowed("sayılan miktar girişi")

    def request_recount(self, line):
        self.not_allowed("yeniden sayım")

    def propose(self, line, reason, explanation, user):
        self.not_allowed("düzeltme önerisi")

    def approve(self, line, user, stock_service):
        self.not_allowed("onay")

    def reject(self, line, user):
        self.not_allowed("ret")

    def not_allowed(self, action):
        raise CountError(f"'{self.name}' durumundaki bir kayıt için {action} yapılamaz.")


class CountingState(CountLineState):
    """Sayımda: miktar girilebilir, yeniden sayılabilir, düzeltme önerilebilir."""

    status = "counting"
    name = "Sayımda"

    def enter_count(self, line, counted_quantity):
        line.counted_quantity = counted_quantity
        line.difference = counted_quantity - line.recorded_quantity  # fark otomatik hesaplanır

    def request_recount(self, line):
        # FR-23: girilen miktar silinir, ürün yeniden sayılır
        line.counted_quantity = None
        line.difference = None

    def propose(self, line, reason, explanation, user):
        if line.counted_quantity is None:
            raise CountError("Önce sayılan miktar girilmelidir.")
        if line.difference == 0:
            raise CountError("Fark olmayan bir kayıt için düzeltme önerilemez.")
        line.reason = reason
        line.explanation = explanation
        line.proposed_by = user
        line.change_state(PendingState())


class PendingState(CountLineState):
    """Bekliyor: Yönetici onaylayabilir veya reddedebilir."""

    status = "pending"
    name = "Bekliyor"

    def approve(self, line, user, stock_service):
        # FR-25: düzeltme ancak onaylanınca stoğa yansır
        stock_service.run(
            "adjustment",
            product=line.product,
            difference=line.difference,
            reason=line.get_reason_display(),
            user=user,
        )
        line.decided_by = user
        line.decided_at = timezone.now()
        line.change_state(ApprovedState())

    def reject(self, line, user):
        line.decided_by = user
        line.decided_at = timezone.now()
        line.change_state(RejectedState())


class ApprovedState(CountLineState):
    """Onaylandı: son durum, hiçbir işleme izin vermez."""

    status = "approved"
    name = "Onaylandı"


class RejectedState(CountLineState):
    """Reddedildi: son durum, hiçbir işleme izin vermez."""

    status = "rejected"
    name = "Reddedildi"


# Veritabanındaki durum adı -> durum sınıfı
STATES = {
    "counting": CountingState,
    "pending": PendingState,
    "approved": ApprovedState,
    "rejected": RejectedState,
}