from datetime import date

from django.test import TestCase

from catalog.models import Location, Product, Supplier
from reservations.exceptions import ReservationError
from reservations.models import Reservation
from reservations.services import ReservationService
from reservations.tests.fake_stock import FakeStockError, FakeStockService


def make_product():
    supplier = Supplier.objects.create(name="Test Supplier")
    location = Location.objects.create(cabinet="Cabinet A", drawer="Drawer 1")
    return Product.objects.create(
        stock_code="AYA-101-ALT", model_name="Shoe buckle", color="Gold",
        category=Product.Category.SHOE_ACCESSORY, default_supplier=supplier, location=location,
    )


class ReservationServiceTests(TestCase):

    def setUp(self):
        """Before each test: a product with 10 units in stock is prepared."""
        self.product = make_product()
        self.stock = FakeStockService()
        self.stock.set_stock(self.product, 10)
        self.service = ReservationService(self.stock)

    def create_reservation(self, quantity, customer_name="Yildiz Shoes"):
        return self.service.create(customer_name, self.product, quantity, date(2026, 12, 20))

    def test_TC_BUS_01_reservation_lowers_available_not_on_hand(self):
        """TC-BUS-01 (FR-18, FR-19): A reservation lowers the available quantity but not the on-hand quantity."""
        self.create_reservation(8)

        balance = self.stock.get_balance(self.product)
        self.assertEqual(balance.on_hand, 10)
        self.assertEqual(balance.reserved, 8)
        self.assertEqual(balance.available(), 2)

    def test_TC_BUS_02_reserved_stock_cannot_be_reserved_again(self):
        """TC-BUS-02 (FR-16, FR-21, B-10): Reserved stock cannot be reserved for another customer; the holding reservation is shown."""
        self.create_reservation(8, "Yildiz Shoes")

        with self.assertRaises(FakeStockError):
            self.create_reservation(5, "Deniz Bags")

        holding = self.service.holding_reservations(self.product)
        self.assertEqual(len(holding), 1)
        self.assertEqual(holding[0].customer_name, "Yildiz Shoes")

    def test_TC_BUS_03_delivery_reduces_on_hand_and_reserved(self):
        """TC-BUS-03 (FR-20): On delivery, the on-hand and reserved quantities decrease together."""
        reservation = self.create_reservation(8)

        self.service.deliver(reservation)

        balance = self.stock.get_balance(self.product)
        self.assertEqual(balance.on_hand, 2)
        self.assertEqual(balance.reserved, 0)
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.DELIVERED)
        self.assertEqual(self.stock.movements, ["issue"])

    def test_TC_BUS_04_cancel_releases_reserved_stock(self):
        """TC-BUS-04 (FR-20): Cancelling releases the reserved quantity; a cancelled reservation cannot be delivered."""
        reservation = self.create_reservation(8)

        self.service.cancel(reservation)

        self.assertEqual(self.stock.get_balance(self.product).available(), 10)
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.CANCELLED)
        with self.assertRaises(ReservationError):
            self.service.deliver(reservation)

    def test_TC_BUS_05_invalid_input_is_rejected(self):
        """TC-BUS-05 (FR-18, NFR-03): A reservation cannot be created with zero quantity or an empty customer name."""
        with self.assertRaises(ReservationError):
            self.create_reservation(0)
        with self.assertRaises(ReservationError):
            self.create_reservation(3, "   ")

        self.assertEqual(Reservation.objects.count(), 0)
        self.assertEqual(self.stock.get_balance(self.product).reserved, 0)
