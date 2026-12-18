from datetime import timedelta
from unittest import mock

from django.utils import timezone

from inventory.services import StockService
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
