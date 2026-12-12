"""
Sayım satırı (fark kaydı) durumları: State deseni (FR-23, FR-24, FR-25).

Her durum, o durumdayken hangi işlemlere izin verildiğini kendisi bilir.
Servis "if status == ..." zincirleri kurmaz; işi o anki durum nesnesine devreder.

Durum geçişleri:
    Sayımda   --düzeltme öner-->  Bekliyor
    Bekliyor  --onayla-->         Onaylandı   (fark stoğa yansır)
    Bekliyor  --reddet-->         Reddedildi  (stok değişmez)
    Sayımda   --say / yeniden say--> Sayımda
Onaylandı ve Reddedildi son durumlardır; hiçbir işleme izin vermezler.
"""
from django.utils import timezone


class CountLineStatus:
    COUNTING = "COUNTING"   # Sayımda: sayılan miktar giriliyor
    PENDING = "PENDING"     # Bekliyor: düzeltme önerildi, Yönetici onayı bekleniyor
    APPROVED = "APPROVED"   # Onaylandı: fark stoğa yansıdı
    REJECTED = "REJECTED"   # Reddedildi: stok değişmedi

    LABELS = {
        COUNTING: "Sayımda",
        PENDING: "Bekliyor",
        APPROVED: "Onaylandı",
        REJECTED: "Reddedildi",
    }


class CountError(Exception):
    """Bir sayım kuralı ihlal edildiğinde fırlatılır."""


class CountLineState:
    """Tüm durumların ortak sınıfı. Varsayılan davranış: işleme izin verme."""

    status = None

    def enter_count(self, line, counted_quantity):
        self._not_allowed("sayılan miktar girişi")

    def request_recount(self, line):
        self._not_allowed("yeniden sayım")

    def propose(self, line, reason, explanation):
        self._not_allowed("düzeltme önerisi")

    def approve(self, line, user, stock):
        self._not_allowed("onay")

    def reject(self, line, user):
        self._not_allowed("ret")

    def _not_allowed(self, action):
        label = CountLineStatus.LABELS[self.status]
        raise CountError(f"'{label}' durumundaki bir kayıt için {action} yapılamaz.")


class CountingState(CountLineState):
    status = CountLineStatus.COUNTING

    def enter_count(self, line, counted_quantity):
        line.counted_quantity = counted_quantity
        line.difference = counted_quantity - line.recorded_quantity

    def request_recount(self, line):
        # FR-23: sayılan miktar silinir, ürün yeniden sayılır.
        line.counted_quantity = None
        line.difference = None

    def propose(self, line, reason, explanation):
        if line.counted_quantity is None:
            raise CountError("Önce sayılan miktar girilmelidir.")
        if line.difference == 0:
            raise CountError("Fark olmayan bir kayıt için düzeltme önerilemez.")
        line.reason = reason
        line.explanation = explanation
        line.status = CountLineStatus.PENDING


class PendingState(CountLineState):
    status = CountLineStatus.PENDING

    def approve(self, line, user, stock):
        # FR-25: düzeltme ancak onaylanınca stoğa yansır.
        stock.apply_adjustment(line.product_id, line.difference, line.reason, user)
        line.status = CountLineStatus.APPROVED
        line.decided_by = user
        line.decided_at = timezone.now()

    def reject(self, line, user):
        line.status = CountLineStatus.REJECTED
        line.decided_by = user
        line.decided_at = timezone.now()


class ApprovedState(CountLineState):
    status = CountLineStatus.APPROVED


class RejectedState(CountLineState):
    status = CountLineStatus.REJECTED


_STATES = {
    state.status: state()
    for state in (CountingState, PendingState, ApprovedState, RejectedState)
}


def state_of(line):
    """Satırın durum alanına karşılık gelen durum nesnesini döndürür."""
    return _STATES[line.status]