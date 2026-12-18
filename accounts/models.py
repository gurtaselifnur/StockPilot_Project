from django.conf import settings
from django.db import models

from catalog.models import Product


class AuditLog(models.Model):
    """A record of every operation that changes stock (FR-04)."""

    ACTION_CHOICES = [
        ('receipt', 'Goods receipt'),
        ('issue', 'Goods issue'),
        ('transfer', 'Transfer'),
        ('adjustment', 'Adjustment'),
        ('reversal', 'Reversal'),
        ('reservation', 'Reservation'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-created_at']
