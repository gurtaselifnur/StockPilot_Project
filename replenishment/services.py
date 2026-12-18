"""Replenishment business rules: creating suggestions, grouping, converting to requests (FR-27..FR-30)."""
from datetime import timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from inventory.models import StockMovement

from .models import PurchaseRequest, PurchaseRequestLine, ReplenishmentSuggestion
from .strategies import LeadTimeStrategy

class ReplenishmentError(Exception):
    """Business rule error that is shown to the user."""


# Allowed transitions between request statuses (FR-30).
# A received or cancelled request can no longer be changed.
ALLOWED_TRANSITIONS = {
    "draft": ["sent", "cancelled"],
    "sent": ["received", "cancelled"],
    "received": [],
    "cancelled": [],
}


class ReplenishmentService:

    def __init__(self, strategy=None):
        # The calculation method is passed in from outside (Strategy pattern).
        self.strategy = strategy or LeadTimeStrategy()

    def create_suggestion(self, product, available, avg_daily_issue):
        """Creates a suggestion if the product is below its minimum level, otherwise returns None (FR-27)."""
        if product.min_stock_level == 0:
            return None  # products without a minimum level are not tracked
        if available >= product.min_stock_level:
            return None  # stock is sufficient

        # If the product already has an open suggestion, a second one is not created.
        if ReplenishmentSuggestion.objects.filter(product=product, status="open").exists():
            return None

        # If the product is already in a draft or sent request, a new suggestion is not needed.
        if PurchaseRequestLine.objects.filter(
            product=product, request__status__in=["draft", "sent"]
        ).exists():
            return None

        supplier = product.default_supplier
        quantity = self.strategy.calculate(
            product.min_stock_level, available, avg_daily_issue, supplier.lead_time_days
        )
        if quantity <= 0:
            return None

        return ReplenishmentSuggestion.objects.create(
            product=product, supplier=supplier, suggested_quantity=quantity
        )
    
    def average_daily_issue(self, product, days=30):
        """Average quantity issued per day over the last `days` days (FR-28)."""
        since = timezone.now() - timedelta(days=days)
        total = StockMovement.objects.filter(
            product=product, movement_type="issue", created_at__gte=since
        ).aggregate(total=Sum("quantity"))["total"] or 0
        # Issues are stored as negative numbers, so the sign is turned around.
        return -total / days
    
    def open_suggestions_by_supplier(self):
        """Groups open suggestions by supplier (FR-29): {supplier: [suggestion, ...]}"""
        groups = {}
        suggestions = ReplenishmentSuggestion.objects.filter(status="open").select_related(
            "product", "supplier"
        )
        for suggestion in suggestions:
            groups.setdefault(suggestion.supplier, []).append(suggestion)
        return groups

    @transaction.atomic
    def convert_to_request(self, quantities, user):
        """Converts the selected suggestions into one draft request (FR-30).

        quantities: {suggestion_id: quantity}. The user can change the suggested quantity.
        If there is an error, nothing is saved (transaction.atomic).
        """
        if not quantities:
            raise ReplenishmentError("You must select at least one suggestion.")
        

        # Keys in form data from the screen are strings ("5"); convert them to numbers.
        try:
            quantities = {int(key): value for key, value in quantities.items()}
        except ValueError:
            raise ReplenishmentError("Invalid suggestion selection.")

        # Check all quantities first; if one is invalid, nothing is created.
        checked = {}
        for suggestion_id, value in quantities.items():
            checked[suggestion_id] = self._check_quantity(value)

        suggestions = list(
            ReplenishmentSuggestion.objects.filter(id__in=quantities.keys(), status="open")
        )
        if len(suggestions) != len(quantities):
            raise ReplenishmentError("One of the selected suggestions was not found or has already been converted.")

        suppliers = {suggestion.supplier_id for suggestion in suggestions}
        if len(suppliers) > 1:
            raise ReplenishmentError("A request can only contain products from one supplier.")

        request = PurchaseRequest.objects.create(supplier=suggestions[0].supplier, created_by=user)
        for suggestion in suggestions:
            PurchaseRequestLine.objects.create(
                request=request, product=suggestion.product, quantity=checked[suggestion.id]
            )
            suggestion.status = "converted"
            suggestion.save()
        return request

    def change_status(self, request, new_status):
        """Changes the request status; rejects a transition that is not allowed (FR-30)."""
        if new_status not in ALLOWED_TRANSITIONS[request.status]:
            raise ReplenishmentError(
                f"A request with status '{request.get_status_display()}' cannot be changed this way."
            )
        request.status = new_status
        request.save()
        return request

    def _check_quantity(self, value):
        """The quantity must be a whole number of 1 or more (NFR-03)."""
        try:
            quantity = int(value)
        except (TypeError, ValueError):
            raise ReplenishmentError("Quantity must be a whole number.")
        if quantity < 1:
            raise ReplenishmentError("Quantity must be at least 1.")
        return quantity
