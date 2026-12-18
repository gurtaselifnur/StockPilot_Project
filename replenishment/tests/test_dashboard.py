from django.contrib.auth.models import Group, User
from django.urls import reverse

from accounts.roles import PURCHASING, WAREHOUSE
from inventory.services import StockService
from replenishment.dashboard import DashboardService
from replenishment.tests.test_services import ServiceTestBase


class DashboardTests(ServiceTestBase):
    """Home page summary (FR-32). product1, product2, product3 have a minimum level of 100."""

    def receive(self, product, quantity):
        StockService().run("receipt", product=product, quantity=quantity,
                           receipt_no="R-1", receipt_quantity=quantity, user=self.user)

    def test_tc_elf_26_critical_stocks(self):
        """TC-ELF-26 → FR-32: only products below the minimum are critical; a product never received counts as 0."""
        self.receive(self.product1, 150)  # 150 ≥ 100, not critical
        self.receive(self.product2, 40)   # 40 < 100, critical
        # product3 was never received → available 0, critical
        critical = DashboardService().critical_stocks()
        self.assertEqual([item["product"] for item in critical], [self.product2, self.product3])
        self.assertEqual(critical[0]["available"], 40)
        self.assertEqual(critical[1]["available"], 0)

    def test_tc_elf_27_open_purchase_requests(self):
        """TC-ELF-27 → FR-32: only draft and sent requests are open; received ones are not shown."""
        s1 = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=0)
        s3 = self.service.create_suggestion(self.product3, available=80, avg_daily_issue=0)
        draft = self.service.convert_to_request({s1.id: 20}, self.user)
        received = self.service.convert_to_request({s3.id: 20}, self.user)
        self.service.change_status(received, "sent")
        self.service.change_status(received, "received")
        self.assertEqual(list(DashboardService().open_purchase_requests()), [draft])

    def test_tc_elf_28_home_page_by_role(self):
        """TC-ELF-28 → FR-32, FR-03: the purchasing officer sees the purchasing summary; warehouse staff do not."""
        self.service.create_suggestion(self.product1, available=80, avg_daily_issue=0)

        self.user.groups.add(Group.objects.get(name=PURCHASING))
        self.client.force_login(self.user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Critical stock")
        self.assertContains(response, "Open reorder suggestions: 1")

        warehouse_user = User.objects.create_user("warehouse1", password="Test.2026a")
        warehouse_user.groups.add(Group.objects.get(name=WAREHOUSE))
        self.client.force_login(warehouse_user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Critical stock")
        self.assertNotContains(response, "Open reorder suggestions")
