from django.conf import settings
from django.db import models

from catalog.models import Location, Product, Supplier
from .exceptions import StockError


class StockBalance(models.Model):
    """Bir ürünün şu anki stok durumu."""

    product = models.OneToOneField(Product, on_delete=models.PROTECT, related_name="balance")
    on_hand = models.PositiveIntegerField(default=0)    # eldeki miktar
    reserved = models.PositiveIntegerField(default=0)   # müşteri için ayrılmış miktar
    version = models.PositiveIntegerField(default=0)    # iyimser kilit için (FR-17)

    def available(self):
        """Satılabilir miktar = eldeki - ayrılmış (FR-19)."""
        return self.on_hand - self.reserved

    def __str__(self):
        return f"{self.product.stock_code}: {self.on_hand} {self.product.get_unit_display()}"

class StockMovementQuerySet(models.QuerySet):
    """Toplu silmeyi engeller: StockMovement.objects.all().delete() (NFR-05)."""

    def delete(self):
        raise StockError("Hareket kayıtları silinemez. Hatalı kaydı ters hareketle düzeltin.")


class StockMovement(models.Model):
    """Her stok hareketinin kaydı. Silinemez ve değiştirilemez (NFR-05)."""

    TYPE_CHOICES = [
        ("receipt", "Mal kabul"),
        ("issue", "Çıkış"),
        ("transfer", "Transfer"),
        ("adjustment", "Düzeltme"),
        ("reversal", "Ters kayıt"),
    ]

    ISSUE_TYPE_CHOICES = [
        ("wholesale", "Toptan satış"),
        ("retail", "Perakende satış"),
        ("sample", "Numune"),
        ("damage", "Fire/hasar"),
        ("return", "Üreticiye iade"),
    ]

    movement_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")
    quantity = models.IntegerField()  # giriş artı (+), çıkış eksi (-)

    # Çıkış için (FR-13)
    issue_type = models.CharField(max_length=20, choices=ISSUE_TYPE_CHOICES, blank=True)

    # Mal kabul için (FR-12)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, null=True, blank=True)
    receipt_no = models.CharField(max_length=50, blank=True)
    receipt_quantity = models.PositiveIntegerField(null=True, blank=True)

    # Transfer için (FR-14)
    from_location = models.ForeignKey(Location, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    to_location = models.ForeignKey(Location, on_delete=models.PROTECT, null=True, blank=True, related_name="+")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Toplu silmeyi engelleyen QuerySet'i kullan
    objects = StockMovementQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        # Kayıt daha önce kaydedildiyse (id'si varsa) değiştirmeye izin verme
        if self.pk:
            raise StockError("Hareket kaydı değiştirilemez.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Tek kaydı silmeyi engelle
        raise StockError("Hareket kaydı silinemez. Hatalı kaydı ters hareketle düzeltin.")

    def update(self, **kwargs):
        # Toplu güncellemeyi de engelle: StockMovement.objects.filter(...).update(...)
        raise StockError("Hareket kayıtları değiştirilemez. Hatalı kaydı ters hareketle düzeltin.")

    