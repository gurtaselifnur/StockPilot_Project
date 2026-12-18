from django.contrib.auth.models import Group, User
from django.urls import reverse

from accounts.roles import PURCHASING, WAREHOUSE
from replenishment.models import PurchaseRequest
from replenishment.tests.test_services import ServiceTestBase


class ViewTests(ServiceTestBase):
    """Integration tests for the screens: request → view → service → database."""

    def setUp(self):
        super().setUp()
        self.user.groups.add(Group.objects.get(name=PURCHASING))
        self.s1 = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.s2 = self.service.create_suggestion(self.product2, available=50, avg_daily_issue=0)

    def test_tc_elf_17_only_purchasing_role_can_enter(self):
        """TC-ELF-17 → FR-03: warehouse staff cannot open the suggestion screen (403); anonymous users go to the login page."""
        url = reverse("replenishment:suggestion_list")
        self.assertEqual(self.client.get(url).status_code, 302)

        warehouse_user = User.objects.create_user("warehouse1", password="Test.2026a")
        warehouse_user.groups.add(Group.objects.get(name=WAREHOUSE))
        self.client.force_login(warehouse_user)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_tc_elf_18_list_grouped_by_supplier(self):
        """TC-ELF-18 → FR-29: the purchasing officer sees the suggestions under supplier headings."""
        self.client.force_login(self.user)
        response = self.client.get(reverse("replenishment:suggestion_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Akın Metal")
        self.assertContains(response, "AYA-101-ALT")
        self.assertContains(response, "AYA-102-NKL")

    def test_tc_elf_19_create_request_from_screen(self):
        """TC-ELF-19 → FR-30: the selected suggestion is converted with the entered quantity; the unselected one stays open."""
        self.client.force_login(self.user)
        response = self.client.post(reverse("replenishment:create_request"), {
            "selected": [self.s1.id],
            f"quantity_{self.s1.id}": "120",
            f"quantity_{self.s2.id}": "999",
        })
        purchase_request = PurchaseRequest.objects.get()
        self.assertRedirects(response, reverse("replenishment:request_detail", args=[purchase_request.pk]))
        self.assertEqual(purchase_request.lines.get().quantity, 120)
        self.s2.refresh_from_db()
        self.assertEqual(self.s2.status, "open")

    def test_tc_elf_20_invalid_quantity_shows_error(self):
        """TC-ELF-20 → FR-30, NFR-03: a negative quantity shows an error message and no request is created."""
        self.client.force_login(self.user)
        response = self.client.post(reverse("replenishment:create_request"), {
            "selected": [self.s1.id],
            f"quantity_{self.s1.id}": "-3",
        }, follow=True)
        self.assertContains(response, "Quantity must be at least 1.")
        self.assertEqual(PurchaseRequest.objects.count(), 0)

    def test_tc_elf_21_change_status_from_screen(self):
        """TC-ELF-21 → FR-30: the status changes from the screen; a transition that is not allowed shows an error message."""
        self.client.force_login(self.user)
        purchase_request = self.service.convert_to_request({self.s1.id: 90}, self.user)
        url = reverse("replenishment:change_status", args=[purchase_request.pk])

        response = self.client.post(url, {"status": "received"}, follow=True)
        self.assertContains(response, "cannot be changed")

        self.client.post(url, {"status": "sent"})
        purchase_request.refresh_from_db()
        self.assertEqual(purchase_request.status, "sent")
