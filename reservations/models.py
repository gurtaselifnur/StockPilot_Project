from django.conf import settings
from django.db import models

from catalog.models import Product
from .exceptions import ReservationError


class Reservation(models.Model):
    """Stock set aside for a customer (company) (FR-18)."""

    ACTIVE = "active"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (DELIVERED, "Delivered"),
        (CANCELLED, "Cancelled"),
    ]

    customer_name = models.CharField("Customer (company)", max_length=100)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="reservations")
    quantity = models.PositiveIntegerField("Quantity")
    delivery_date = models.DateField("Delivery date")
    deposit_received = models.BooleanField("Deposit received", default=False)
    note = models.TextField("Note", blank=True)
    status = models.CharField("Status", max_length=20, choices=STATUS_CHOICES, default=ACTIVE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["delivery_date"]

    def __str__(self):
        return f"{self.customer_name} - {self.product.stock_code} ({self.quantity})"

    def is_active(self):
        return self.status == self.ACTIVE

    # The status changes only through these methods (encapsulation)
    def mark_delivered(self):
        self.check_active()
        self.status = self.DELIVERED

    def mark_cancelled(self):
        self.check_active()
        self.status = self.CANCELLED

    def check_active(self):
        if not self.is_active():
            raise ReservationError("Only an active reservation can be delivered or cancelled.")
