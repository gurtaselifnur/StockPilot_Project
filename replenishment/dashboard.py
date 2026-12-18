"""Data for the home page summary (FR-32)."""
from catalog.models import Product

from .models import PurchaseRequest, ReplenishmentSuggestion


class DashboardService:

    def critical_stocks(self):
        """Products whose available quantity is below the minimum level."""
        critical = []
        products = Product.objects.filter(min_stock_level__gt=0).select_related("balance")
        for product in products.order_by("stock_code"):
            # A product that was never received has no balance yet, so its stock is 0.
            balance = getattr(product, "balance", None)
            available = balance.available() if balance else 0
            if available < product.min_stock_level:
                critical.append({"product": product, "available": available})
        return critical

    def open_suggestion_count(self):
        return ReplenishmentSuggestion.objects.filter(status="open").count()

    def open_purchase_requests(self):
        """Requests that are not finished yet (draft or sent)."""
        return PurchaseRequest.objects.filter(status__in=["draft", "sent"]).select_related("supplier")
