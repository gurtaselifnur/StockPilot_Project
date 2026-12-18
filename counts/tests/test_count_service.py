from django.contrib.auth.models import User
from django.test import TestCase

from catalog.models import Location, Product, Supplier
from counts.exceptions import CountError
from counts.services import CountService
from reservations.tests.fake_stock import FakeStockService


class CountServiceTests(TestCase):

    def setUp(self):
        """Before each test: a count is started for a product with 10 units on record."""
        supplier = Supplier.objects.create(name="Test Supplier")
        location = Location.objects.create(cabinet="Cabinet A", drawer="Drawer 1")
        self.product = Product.objects.create(
            stock_code="AYA-101-ALT", model_name="Shoe buckle", color="Gold",
            category=Product.Category.SHOE_ACCESSORY, default_supplier=supplier, location=location,
        )
        self.manager = User.objects.create_user("manager")

        self.stock = FakeStockService()
        self.stock.set_stock(self.product, 10)
        self.service = CountService(self.stock)

        stock_count = self.service.start_count([self.product])
        self.line = stock_count.lines.first()

    def count_and_propose(self, counted=8, reason="sample"):
        self.service.enter_count(self.line, counted)
        self.service.propose_adjustment(self.line, reason)

    def test_TC_BUS_06_difference_is_calculated(self):
        """TC-BUS-06 (FR-22): When the counted quantity is entered, the difference is calculated automatically."""
        self.assertEqual(self.line.recorded_quantity, 10)

        self.service.enter_count(self.line, 8)

        self.assertEqual(self.line.difference, -2)

    def test_TC_BUS_07_adjustment_without_reason_is_rejected(self):
        """TC-BUS-07 (FR-24): An adjustment without a reason is rejected; the 'Other' reason requires an explanation."""
        self.service.enter_count(self.line, 8)

        with self.assertRaises(CountError):
            self.service.propose_adjustment(self.line, reason="")
        with self.assertRaises(CountError):
            self.service.propose_adjustment(self.line, reason="other")

        self.assertEqual(self.line.status, "counting")

    def test_TC_BUS_08_approved_adjustment_updates_stock_once(self):
        """TC-BUS-08 (FR-25): An approved difference is applied to stock; it cannot be approved again."""
        self.count_and_propose(counted=8)
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 10)  # unchanged before approval

        self.service.approve(self.line, user=self.manager)

        self.assertEqual(self.stock.get_balance(self.product).on_hand, 8)
        self.assertEqual(self.line.status, "approved")
        with self.assertRaises(CountError):
            self.service.approve(self.line, user=self.manager)
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 8)

    def test_TC_BUS_09_rejected_adjustment_does_not_change_stock(self):
        """TC-BUS-09 (FR-25): A rejected difference does not change stock and cannot be approved later."""
        self.count_and_propose(counted=8)

        self.service.reject(self.line, user=self.manager)

        self.assertEqual(self.stock.get_balance(self.product).on_hand, 10)
        self.assertEqual(self.line.status, "rejected")
        with self.assertRaises(CountError):
            self.service.approve(self.line, user=self.manager)

    def test_TC_BUS_10_recount(self):
        """TC-BUS-10 (FR-23): A recount can be requested, but not after an adjustment is proposed."""
        self.service.enter_count(self.line, 8)
        self.service.request_recount(self.line)
        self.assertIsNone(self.line.counted_quantity)

        self.service.enter_count(self.line, 10)
        with self.assertRaises(CountError):  # no adjustment when there is no difference
            self.service.propose_adjustment(self.line, "sample")

        self.service.enter_count(self.line, 9)
        self.service.propose_adjustment(self.line, "loss")
        with self.assertRaises(CountError):
            self.service.request_recount(self.line)

    def test_TC_BUS_11_adjustment_history(self):
        """TC-BUS-11 (FR-26): The adjustment history lists the reason, difference and approver."""
        self.count_and_propose(counted=8, reason="sample")
        self.service.approve(self.line, user=self.manager)

        history = list(self.service.adjustment_history())

        self.assertEqual(len(history), 1)
        record = history[0]
        self.assertEqual(record.recorded_quantity, 10)
        self.assertEqual(record.counted_quantity, 8)
        self.assertEqual(record.difference, -2)
        self.assertEqual(record.get_reason_display(), "Sample")
        self.assertEqual(record.decided_by, self.manager)