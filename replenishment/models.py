from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from catalog.models import Product, Supplier


class ReplenishmentSuggestion(models.Model):
    """Reorder suggestion: created for a product that falls below its minimum level (FR-27)."""

    STATUS_CHOICES = [
        ("open", "Open"),
        ("converted", "Converted to request"),
    ]

    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    suggested_quantity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")

    def __str__(self):
        return f"{self.product.stock_code} - {self.suggested_quantity}"


class PurchaseRequest(models.Model):
    """Purchase request: sent to a single supplier (FR-30)."""

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("sent", "Sent"),
        ("received", "Received"),
        ("cancelled", "Cancelled"),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Request #{self.pk} - {self.supplier.name}"


class PurchaseRequestLine(models.Model):
    """One product line of a request."""

    request = models.ForeignKey(PurchaseRequest, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    def __str__(self):
        return f"{self.product.stock_code} x {self.quantity}"