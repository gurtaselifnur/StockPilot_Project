from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.roles import WAREHOUSE
from catalog.models import Location, Product, Supplier
from inventory.services import StockService


class StockScreenTests(TestCase):

    def setUp(self):
        # A logged-in warehouse user and one product
        self.user = User.objects.create_user("warehouse", password="test1234")
        self.user.groups.add(Group.objects.get(name=WAREHOUSE))
        self.client.login(username="warehouse", password="test1234")
        supplier = Supplier.objects.create(name="Test Supplier")
        location = Location.objects.create(cabinet="A", drawer="1")
        self.product = Product.objects.create(
            stock_code="SHOE-101", model_name="Buckle", color="Gold",
            category="shoe_accessory", default_supplier=supplier, location=location,
        )

    def test_pel_06_receipt_form_updates_stock(self):
        """TC-PEL-06 → FR-12, FR-15 (integration): Submitting the receipt form increases stock
        and the movement appears on the product page."""
        response = self.client.post(reverse("inventory:receive", args=[self.product.pk]), {
            "receipt_no": "R-1", "receipt_quantity": 10, "quantity": 10, "note": "",
        })
        self.assertRedirects(response, reverse("catalog:product_detail", args=[self.product.pk]))
        self.assertEqual(StockService().get_balance(self.product).on_hand, 10)

        page = self.client.get(reverse("catalog:product_detail", args=[self.product.pk]))
        self.assertContains(page, "Goods receipt")

    def test_pel_07_issue_form_shows_error_when_not_enough_stock(self):
        """TC-PEL-07 → FR-16 (integration): Issuing more than the stock shows an error on the form."""
        response = self.client.post(reverse("inventory:issue", args=[self.product.pk]), {
            "issue_type": "retail", "quantity": 5, "note": "",
        })
        self.assertContains(response, "Not enough available stock.")
        self.assertEqual(StockService().get_balance(self.product).on_hand, 0)


        