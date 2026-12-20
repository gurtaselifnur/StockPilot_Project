from django.contrib.auth.models import Group
from django.urls import reverse

from accounts.roles import PURCHASING, WAREHOUSE
from replenishment.tests.test_services import ServiceTestBase


class GoodsReceiptLinkTests(ServiceTestBase):
    """FR-31: a received request opens the goods receipt form with the quantity already filled in."""

    def setUp(self):
        super().setUp()
        self.user.groups.add(Group.objects.get(name=PURCHASING))
        suggestion = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.purchase_request = self.service.convert_to_request({suggestion.id: 90}, self.user)
        self.detail_url = reverse("replenishment:request_detail", args=[self.purchase_request.pk])
        self.receive_url = reverse("inventory:receive", args=[self.product1.pk]) + "?receipt_quantity=90"

    def test_tc_elf_29_link_only_for_received_request(self):
        """TC-ELF-29 → FR-31: the goods receipt link appears only after the request is received, and only for warehouse staff."""
        self.user.groups.add(Group.objects.get(name=WAREHOUSE))
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(self.detail_url), self.receive_url)  # draft

        self.service.change_status(self.purchase_request, "sent")
        self.service.change_status(self.purchase_request, "received")
        self.assertContains(self.client.get(self.detail_url), self.receive_url)

        self.user.groups.remove(Group.objects.get(name=WAREHOUSE))  # purchasing only
        self.assertNotContains(self.client.get(self.detail_url), self.receive_url)

    def test_tc_elf_30_receipt_form_is_prefilled(self):
        """TC-ELF-30 → FR-31: the goods receipt form opens with the quantity on the delivery note filled in."""
        self.user.groups.add(Group.objects.get(name=WAREHOUSE))
        self.client.force_login(self.user)
        response = self.client.get(self.receive_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["receipt_quantity"].value(), "90")
        self.assertContains(response, 'value="90"')
