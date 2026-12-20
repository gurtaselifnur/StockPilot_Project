from django.conf import settings
from django.db import models

from catalog.models import Product
from .states import STATES


class StockCount(models.Model):
    """A stock count session (FR-22)."""

    started_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Count #{self.id}"


class CountLine(models.Model):
    """One product line in a stock count. It plays the Context role in the State pattern."""

    STATUS_CHOICES = [
        ("counting", "Counting"),
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    REASON_CHOICES = [
        ("sample", "Sample"),
        ("entry_error", "Entry error"),
        ("loss", "Loss"),
        ("damage", "Damage"),
        ("other", "Other"),
    ]

    stock_count = models.ForeignKey(StockCount, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="count_lines")
    recorded_quantity = models.PositiveIntegerField("Recorded quantity")
    counted_quantity = models.PositiveIntegerField("Counted quantity", null=True, blank=True)
    difference = models.IntegerField("Difference", null=True, blank=True)
    reason = models.CharField("Reason", max_length=20, choices=REASON_CHOICES, blank=True)
    explanation = models.TextField("Explanation", blank=True)
    status = models.CharField("Status", max_length=20, choices=STATUS_CHOICES, default="counting")
    proposed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    null=True, blank=True, related_name="+")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, blank=True, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.product.stock_code}: {self.get_status_display()}"

    # ---- State pattern ----
    # The Context keeps its current state. So that the state can be stored in the
    # database, it is kept by name in the "status" field; get_state() creates the
    # state object from that name.

    def get_state(self):
        return STATES[self.status]()

    def change_state(self, new_state):
        self.status = new_state.status

    # The Context delegates every request to its current state object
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
