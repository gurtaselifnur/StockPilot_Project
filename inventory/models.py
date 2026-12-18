from django.conf import settings
from django.db import models

from catalog.models import Location, Product, Supplier
from .exceptions import StockError

class StockBalance(models.Model):
    """Current stock status of a product."""

    product = models.OneToOneField(Product, on_delete=models.PROTECT, related_name="balance")
    on_hand = models.PositiveIntegerField(default=0)    # quantity physically in stock
    reserved = models.PositiveIntegerField(default=0)   # quantity reserved for customers
    version = models.PositiveIntegerField(default=0)    # for optimistic locking (FR-17)

    def available(self):
        """Sellable quantity = on hand - reserved (FR-19)."""
        return self.on_hand - self.reserved

    def __str__(self):
        return f"{self.product.stock_code}: {self.on_hand} {self.product.get_unit_display()}"


class StockMovementQuerySet(models.QuerySet):
    """Blocks bulk delete and bulk update (NFR-05)."""

    def delete(self):
        raise StockError("Stock movements cannot be deleted. Fix a wrong record with a reversal.")

    def update(self, **kwargs):
        # Block bulk update: StockMovement.objects.filter(...).update(...)
        raise StockError("Stock movements cannot be changed. Fix a wrong record with a reversal.")


class StockMovement(models.Model):
    """Record of every stock movement. Cannot be deleted or modified (NFR-05)."""

    TYPE_CHOICES = [
        ("receipt", "Goods receipt"),
        ("issue", "Issue"),
        ("transfer", "Transfer"),
        ("adjustment", "Adjustment"),
        ("reversal", "Reversal"),
    ]

    ISSUE_TYPE_CHOICES = [
        ("wholesale", "Wholesale"),
        ("retail", "Retail"),
        ("sample", "Sample"),
        ("damage", "Damage/loss"),
        ("return", "Return to supplier"),
    ]

    movement_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")
    quantity = models.IntegerField()  # incoming is positive (+), outgoing is negative (-)

    # For issues (FR-13)
    issue_type = models.CharField(max_length=20, choices=ISSUE_TYPE_CHOICES, blank=True)

    # For goods receipts (FR-12)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, null=True, blank=True)
    receipt_no = models.CharField(max_length=50, blank=True)
    receipt_quantity = models.PositiveIntegerField(null=True, blank=True)

    # For transfers (FR-14)
    from_location = models.ForeignKey(Location, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    to_location = models.ForeignKey(Location, on_delete=models.PROTECT, null=True, blank=True, related_name="+")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Use the QuerySet that blocks bulk delete and bulk update
    objects = StockMovementQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        # If the record already has an id, it was saved before: do not allow changes
        if self.pk:
            raise StockError("A stock movement cannot be changed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Block deleting a single record
        raise StockError("A stock movement cannot be deleted. Fix a wrong record with a reversal.")

    