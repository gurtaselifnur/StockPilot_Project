from datetime import timedelta
from unittest import mock

from django.utils import timezone

from inventory.events import StockChangedEvent
from inventory.services import StockService
from replenishment.listeners import ReplenishmentListener
from replenishment.models import ReplenishmentSuggestion
from replenishment.tests.test_services import ServiceTestBase


class StockTestBase(ServiceTestBase):
    """Adds helpers that change stock through Pelin's StockService."""

    def receive(self, quantity):
        StockService().run("receipt", product=self.product1, quantity=quantity,
                           receipt_no="R-1", receipt_quantity=quantity, user=self.user)

    def issue(self, quantity):
        StockService().run("issue", product=self.product1, quantity=quantity,
                           issue_type="retail", user=self.user)


class AverageDailyIssueTests(StockTestBase):

    def test_tc_elf_22_average_of_last_30_days(self):
        """TC-ELF-22 → FR-28: the average counts only issues of the last 30 days; receipts are ignored."""
        self.receive(1000)
        thirty_five_days_ago = timezone.now() - timedelta(days=35)
        with mock.patch("django.utils.timezone.now", return_value=thirty_five_days_ago):
            self.issue(300)  # too old, not counted
        self.issue(40)
        self.issue(20)
        self.assertEqual(self.service.average_daily_issue(self.product1), 2)  # (40 + 20) / 30

    def test_tc_elf_23_no_issues_means_zero(self):
        """TC-ELF-23 → FR-28: a product without issues has an average of 0."""
        self.assertEqual(self.service.average_daily_issue(self.product1), 0)

class ObserverTests(StockTestBase):

    def test_tc_elf_04_issue_below_minimum_creates_suggestion(self):
        """TC-ELF-04 → FR-27 (Integration): an issue that drops stock below the minimum automatically creates a suggestion."""
        self.receive(105)
        self.assertEqual(ReplenishmentSuggestion.objects.count(), 0)  # 105 ≥ 100, no suggestion

        self.issue(10)  # available 95 < 100
        suggestion = ReplenishmentSuggestion.objects.get()
        self.assertEqual(suggestion.product, self.product1)
        self.assertEqual(suggestion.suggested_quantity, 8)  # 100 + (10/30)×7 − 95 = 7.33 → 8

    def test_tc_elf_24_listener_creates_suggestion(self):
        """TC-ELF-24 → FR-27 (Unit): a StockChangedEvent below the minimum creates a suggestion."""
        event = StockChangedEvent(self.product1, "issue", on_hand=80, reserved=0, user=self.user)
        ReplenishmentListener().on_stock_changed(event)
        self.assertEqual(ReplenishmentSuggestion.objects.get().suggested_quantity, 20)  # 100 + 0×7 − 80

    def test_tc_elf_25_reservation_below_minimum_creates_suggestion(self):
        """TC-ELF-25 → FR-27 (Integration): reserving stock lowers the available quantity and creates a suggestion."""
        self.receive(120)
        StockService().change_reserved(self.product1, 50, self.user)  # available 70 < 100
        self.assertEqual(ReplenishmentSuggestion.objects.count(), 1)
