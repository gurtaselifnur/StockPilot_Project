"""Data for the home page summary (FR-32)."""
from catalog.models import Product
from counts.models import CountLine
from reservations.models import Reservation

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

    
    def open_reservations(self):
        """Active reservations, the nearest delivery date first (Buse's module)."""
        return Reservation.objects.filter(status=Reservation.ACTIVE).select_related("product")

    def pending_adjustments(self):
        """Count differences waiting for the manager's approval (Buse's module)."""
        return CountLine.objects.filter(status="pending").select_related("product", "proposed_by")
