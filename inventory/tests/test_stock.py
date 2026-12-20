from django.contrib.auth.models import User
from django.test import TestCase

from catalog.models import Location, Product, Supplier
from inventory.exceptions import ConcurrencyError, NotEnoughStockError, StockError
from inventory.models import StockMovement
from inventory.services import StockService

class StockTests(TestCase):

    def setUp(self):
        # Prepare sample data before each test
        self.user = User.objects.create_user("testuser", password="test1234")
        supplier = Supplier.objects.create(name="Test Supplier")
        location = Location.objects.create(cabinet="A", drawer="1")
        self.product = Product.objects.create(
            stock_code="SHOE-101", model_name="Buckle", color="Gold",
            category="shoe_accessory", default_supplier=supplier, location=location,
        )
        self.service = StockService()

    def receive(self, quantity):
        # Helper: receive goods for the product
        self.service.run("receipt", product=self.product, quantity=quantity,
                         receipt_no="R-1", receipt_quantity=quantity, user=self.user)

    def on_hand(self):
        return self.service.get_balance(self.product).on_hand

    def test_pel_01_receipt_increases_stock(self):
        """TC-PEL-01 → FR-12: A goods receipt increases the on-hand quantity."""
        self.receive(100)
        self.assertEqual(self.on_hand(), 100)

    def test_pel_02_receipt_difference_without_note_rejected(self):
        """TC-PEL-02 → FR-12: A receipt whose counted quantity differs from the
        delivery note is rejected if no explanation is given."""
        with self.assertRaises(StockError):
            self.service.run("receipt", product=self.product, quantity=95,
                             receipt_no="R-2", receipt_quantity=100, user=self.user)
        self.assertEqual(self.on_hand(), 0)

    def test_pel_03_issue_more_than_stock_rejected(self):
        """TC-PEL-03 → FR-16: Issuing more than the available quantity is rejected;
        stock never goes negative."""
        self.receive(10)
        with self.assertRaises(NotEnoughStockError):
            self.service.run("issue", product=self.product, quantity=11,
                             issue_type="retail", user=self.user)
        self.assertEqual(self.on_hand(), 10)

    def test_pel_04_concurrent_issues(self):
        """TC-PEL-04 → FR-17, NFR-02: With 10 in stock, two operations try to issue 8 each
        at the same time; one succeeds, the other is rejected, and the balance stays at 2."""
        self.receive(10)

        # Operation A reads the balance (10 units)
        balance_read_by_a = self.service.get_balance(self.product)

        # Before A writes, operation B completes an issue of 8
        self.service.run("issue", product=self.product, quantity=8,
                         issue_type="retail", user=self.user)

        # A tries to write using stale data (thinks there are 10) -> rejected because version changed
        with self.assertRaises(ConcurrencyError):
            self.service.save_balance(balance_read_by_a, 2, 0)

        self.assertEqual(self.on_hand(), 2)

    def test_pel_05_movement_cannot_be_deleted_or_changed(self):
        """TC-PEL-05 → NFR-05: Stock movement records cannot be deleted or modified."""
        self.receive(10)
        record = StockMovement.objects.first()

        with self.assertRaises(StockError):
            record.delete()                          # single delete
        with self.assertRaises(StockError):
            StockMovement.objects.all().delete()     # bulk delete
        with self.assertRaises(StockError):
            StockMovement.objects.filter(id=record.id).update(quantity=999)  # bulk update

        self.assertEqual(StockMovement.objects.count(), 1)

    def test_pel_08_transfer_changes_location(self):
        """TC-PEL-08 → FR-14: A transfer moves the product to the new location and is recorded as a movement with the old and new location; the quantity does not change."""
        self.receive(10)
        old_location = self.product.location
        new_location = Location.objects.create(cabinet="B", drawer="2")

        self.service.run("transfer", product=self.product, to_location=new_location, user=self.user)
        
        self.product.refresh_from_db()
        self.assertEqual(self.product.location, new_location)
        self.assertEqual(self.on_hand(), 10)

        record = StockMovement.objects.get(movement_type="transfer")
        self.assertEqual(record.from_location, old_location)
        self.assertEqual(record.to_location, new_location)
