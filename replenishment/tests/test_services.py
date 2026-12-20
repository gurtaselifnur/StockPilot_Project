from django.contrib.auth.models import User
from django.test import TestCase

from catalog.models import Location, Product, Supplier
from replenishment.models import PurchaseRequest, ReplenishmentSuggestion
from replenishment.services import ReplenishmentError, ReplenishmentService
from replenishment.strategies import FixedQuantityStrategy


class ServiceTestBase(TestCase):
    """Shared test data: 2 suppliers, 3 products, 1 user."""

    def setUp(self):
        location = Location.objects.create(cabinet="Cabinet A", drawer="Drawer 1")
        self.supplier_a = Supplier.objects.create(name="Akın Metal", lead_time_days=7)
        self.supplier_b = Supplier.objects.create(name="Yıldız Toka", lead_time_days=5)
        self.product1 = self.make_product("AYA-101-ALT", 100, self.supplier_a, location)
        self.product2 = self.make_product("AYA-102-NKL", 100, self.supplier_a, location)
        self.product3 = self.make_product("CNA-203-ANT", 100, self.supplier_b, location)
        self.user = User.objects.create_user("elif", password="Test.2026a")
        self.service = ReplenishmentService()

    def make_product(self, code, min_level, supplier, location):
        return Product.objects.create(
            stock_code=code, model_name="Buckle", color="Gold",
            category=Product.Category.SHOE_ACCESSORY, unit=Product.Unit.PAIR,
            min_stock_level=min_level, default_supplier=supplier, location=location,
        )


class CreateSuggestionTests(ServiceTestBase):

    def test_tc_elf_08_below_min_creates_suggestion(self):
        """TC-ELF-08 → FR-27: a suggestion is created when the available quantity is below the minimum."""
        suggestion = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.assertEqual(suggestion.suggested_quantity, 90)  # 100 + 10×7 − 80
        self.assertEqual(suggestion.supplier, self.supplier_a)
        self.assertEqual(suggestion.status, "open")

    def test_tc_elf_09_enough_stock_no_suggestion(self):
        """TC-ELF-09 → FR-27: no suggestion when stock is equal to or above the minimum."""
        self.assertIsNone(self.service.create_suggestion(self.product1, available=100, avg_daily_issue=10))
        self.assertEqual(ReplenishmentSuggestion.objects.count(), 0)

    def test_tc_elf_02_no_second_open_suggestion(self):
        """TC-ELF-02 → FR-27: no second suggestion while the product already has an open one."""
        self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.assertIsNone(self.service.create_suggestion(self.product1, available=50, avg_daily_issue=10))
        self.assertEqual(ReplenishmentSuggestion.objects.count(), 1)

    def test_tc_elf_10_product_in_active_request_no_suggestion(self):
        """TC-ELF-10 → FR-27: no new suggestion when the product is already in a request."""
        suggestion = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.service.convert_to_request({suggestion.id: 90}, self.user)
        self.assertIsNone(self.service.create_suggestion(self.product1, available=40, avg_daily_issue=10))

    def test_tc_elf_11_strategy_can_be_changed(self):
        """TC-ELF-11 → FR-28: when the service is given another strategy, the quantity is calculated with it."""
        service = ReplenishmentService(strategy=FixedQuantityStrategy(250))
        suggestion = service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.assertEqual(suggestion.suggested_quantity, 250)


class PurchaseRequestTests(ServiceTestBase):

    def setUp(self):
        super().setUp()
        self.s1 = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.s2 = self.service.create_suggestion(self.product2, available=50, avg_daily_issue=0)
        self.s3 = self.service.create_suggestion(self.product3, available=10, avg_daily_issue=0)

    def test_tc_elf_12_grouped_by_supplier(self):
        """TC-ELF-12 → FR-29: suggestions are grouped by supplier."""
        groups = self.service.open_suggestions_by_supplier()
        self.assertEqual(len(groups[self.supplier_a]), 2)
        self.assertEqual(len(groups[self.supplier_b]), 1)

    def test_tc_elf_13_convert_with_edited_quantity(self):
        """TC-ELF-13 → FR-30: a suggestion is converted into a draft request with an edited quantity."""
        request = self.service.convert_to_request({self.s1.id: 120, self.s2.id: 50}, self.user)
        self.assertEqual(request.status, "draft")
        self.assertEqual(request.supplier, self.supplier_a)
        self.assertEqual(request.lines.count(), 2)
        self.assertEqual(request.lines.get(product=self.product1).quantity, 120)
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.status, "converted")

    def test_tc_elf_14_invalid_quantity_rejected(self):
        """TC-ELF-14 → FR-30, NFR-03: zero, negative or non-numeric quantities are rejected and nothing is saved."""
        for wrong_value in [0, -5, "abc"]:
            with self.assertRaises(ReplenishmentError):
                self.service.convert_to_request({self.s1.id: wrong_value}, self.user)
        self.assertEqual(PurchaseRequest.objects.count(), 0)
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.status, "open")

    def test_tc_elf_15_different_suppliers_rejected(self):
        """TC-ELF-15 → FR-29, FR-30: suggestions from different suppliers cannot go into the same request."""
        with self.assertRaises(ReplenishmentError):
            self.service.convert_to_request({self.s1.id: 10, self.s3.id: 10}, self.user)
        self.assertEqual(PurchaseRequest.objects.count(), 0)

    def test_tc_elf_05_status_transitions(self):
        """TC-ELF-05 → FR-30: Draft → Sent → Received; a received request cannot be cancelled."""
        request = self.service.convert_to_request({self.s1.id: 90}, self.user)
        with self.assertRaises(ReplenishmentError):
            self.service.change_status(request, "received")  # a draft cannot go directly to received
        self.service.change_status(request, "sent")
        self.service.change_status(request, "received")
        with self.assertRaises(ReplenishmentError):
            self.service.change_status(request, "cancelled")
        request.refresh_from_db()
        self.assertEqual(request.status, "received")


    def test_tc_elf_16_string_keys_from_form(self):
        """TC-ELF-16 → FR-30: data from the screen arrives as strings ({"5": "90"}); the request is still created."""
        request = self.service.convert_to_request({str(self.s1.id): "120"}, self.user)
        self.assertEqual(request.lines.get().quantity, 120)
