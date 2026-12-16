from django.conf import settings
from django.db import models

from catalog.models import Product
from .states import STATES


class StockCount(models.Model):
    """Bir sayım oturumu (FR-22)."""

    started_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Sayım #{self.id}"


class CountLine(models.Model):
    """Sayımdaki bir ürünün satırı. State deseninde Context rolündedir."""

    STATUS_CHOICES = [
        ("counting", "Sayımda"),
        ("pending", "Bekliyor"),
        ("approved", "Onaylandı"),
        ("rejected", "Reddedildi"),
    ]

    REASON_CHOICES = [
        ("sample", "Numune"),
        ("entry_error", "Giriş hatası"),
        ("loss", "Kayıp"),
        ("damage", "Hasar"),
        ("other", "Diğer"),
    ]

    stock_count = models.ForeignKey(StockCount, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="count_lines")
    recorded_quantity = models.PositiveIntegerField("Kayıtlı miktar")
    counted_quantity = models.PositiveIntegerField("Sayılan miktar", null=True, blank=True)
    difference = models.IntegerField("Fark", null=True, blank=True)
    reason = models.CharField("Neden", max_length=20, choices=REASON_CHOICES, blank=True)
    explanation = models.TextField("Açıklama", blank=True)
    status = models.CharField("Durum", max_length=20, choices=STATUS_CHOICES, default="counting")
    proposed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    null=True, blank=True, related_name="+")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, blank=True, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.product.stock_code}: {self.get_status_display()}"

    # ---- State deseni ----
    # Context, o anki durum nesnesini tutar. Durum veritabanında saklanabilmesi için
    # "status" alanında adıyla tutulur; get_state() bu addan durum nesnesini oluşturur.

    def get_state(self):
        return STATES[self.status]()

    def change_state(self, new_state):
        self.status = new_state.status

    # Context, her isteği o anki durum nesnesine devreder
    def enter_count(self, counted_quantity):
        self.get_state().enter_count(self, counted_quantity)

    def request_recount(self):
        self.get_state().request_recount(self)

    def propose(self, reason, explanation, user):
        self.get_state().propose(self, reason, explanation, user)

    def approve(self, user, stock_service):
        self.get_state().approve(self, user, stock_service)

    def reject(self, user):
        self.get_state().reject(self, user)