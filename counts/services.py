from django.db import transaction

from .exceptions import CountError
from .models import CountLine, StockCount
from reservations.stock_port import StockServicePort


class CountService:
    """Business rules for stock counts and adjustments (FR-22 ... FR-26).

    The state rules live in CountLine and the state classes (State pattern).
    Only a Manager can approve; this is enforced on the screens with Arzu's role check.
    """

    def __init__(self, stock_service: StockServicePort):
        self.stock = stock_service

    def start_count(self, products, user=None):
        """FR-22: Starts a count for the selected products; recorded quantities are saved as they are now."""
        if not products:
            raise CountError("At least one product must be selected for the count.")
        with transaction.atomic():
            stock_count = StockCount.objects.create(started_by=user)
            for product in products:
                CountLine.objects.create(
                    stock_count=stock_count,
                    product=product,
                    recorded_quantity=self.stock.get_balance(product).on_hand,
                )
        return stock_count

    def enter_count(self, line, counted_quantity):
        """FR-22: The counted quantity is entered and the difference is calculated."""
        if counted_quantity is None or counted_quantity < 0:
            raise CountError("The counted quantity must be zero or greater.")
        line.enter_count(counted_quantity)
        line.save()

    def request_recount(self, line):
        """FR-23: Requests a recount."""
        line.request_recount()
        line.save()

    def propose_adjustment(self, line, reason, explanation="", user=None):
        """FR-24: An adjustment cannot be proposed without a reason."""
        valid_reasons = [code for code, label in CountLine.REASON_CHOICES]
        if reason not in valid_reasons:
            raise CountError("An adjustment reason must be selected.")
        explanation = (explanation or "").strip()
        if reason == "other" and not explanation:
            raise CountError("An explanation is required for the 'Other' reason.")
        line.propose(reason, explanation, user)
        line.save()

    def approve(self, line, user=None):
        """FR-25: An approved difference is applied to stock."""
        with transaction.atomic():
            line.approve(user, self.stock)
            line.save()

    def reject(self, line, user=None):
        """FR-25: A rejected difference does not change stock."""
        line.reject(user)
        line.save()

    def adjustment_history(self):
        """FR-26: Adjustment history (proposed, approved and rejected differences)."""
        return CountLine.objects.exclude(status="counting")
