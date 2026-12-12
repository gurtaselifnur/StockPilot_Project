"""
Rezervasyon servisi unit testleri.

Test ID'leri test raporu ve izlenebilirlik tablosunda kullanılır.
Veritabanı gerekmediği için SimpleTestCase kullanılır.
"""
from datetime import date

from django.test import SimpleTestCase

from reservations.services import ReservationError, ReservationService, ReservationStatus
from reservations.stock_gateway import InsufficientStockError
from reservations.tests.fakes import FakeReservationRepository, FakeStockGateway

PRODUCT_ID = 1
DELIVERY_DATE = date(2026, 12, 20)


class ReservationServiceTests(SimpleTestCase):

    def setUp(self):
        """Her testten önce çalışır: 10 adet stoğu olan bir ürün hazırlar."""
        self.stock = FakeStockGateway()
        self.repository = FakeReservationRepository()
        self.service = ReservationService(self.stock, self.repository)
        self.stock.set_balance(PRODUCT_ID, on_hand=10)

    def create_reservation(self, quantity, customer_name="Yıldız Ayakkabı"):
        return self.service.create(
            customer_name=customer_name,
            product_id=PRODUCT_ID,
            quantity=quantity,
            delivery_date=DELIVERY_DATE,
        )

    def test_TC_BUS_01_reservation_lowers_available_not_on_hand(self):
        """TC-BUS-01 (FR-18, FR-19): Rezervasyon kullanılabilir miktarı düşürür, eldeki miktarı değiştirmez."""
        self.create_reservation(quantity=8)

        balance = self.stock.get_balance(PRODUCT_ID)
        self.assertEqual(balance.on_hand, 10)
        self.assertEqual(balance.reserved, 8)
        self.assertEqual(balance.available, 2)

    def test_TC_BUS_02_reserved_stock_cannot_be_reserved_again(self):
        """TC-BUS-02 (FR-16, FR-21, B-10): Ayrılmış mal başka müşteriye ayrılamaz; stoğu tutan rezervasyon gösterilir."""
        self.create_reservation(quantity=8, customer_name="Yıldız Ayakkabı")

        with self.assertRaises(InsufficientStockError):
            self.create_reservation(quantity=5, customer_name="Deniz Çanta")

        holding = self.service.holding_reservations(PRODUCT_ID)
        self.assertEqual(len(holding), 1)
        self.assertEqual(holding[0].customer_name, "Yıldız Ayakkabı")

    def test_TC_BUS_03_delivery_reduces_on_hand_and_reserved(self):
        """TC-BUS-03 (FR-20): Teslimde eldeki ve ayrılmış miktar birlikte düşer."""
        reservation = self.create_reservation(quantity=8)

        self.service.deliver(reservation.id)

        balance = self.stock.get_balance(PRODUCT_ID)
        self.assertEqual(balance.on_hand, 2)
        self.assertEqual(balance.reserved, 0)
        self.assertEqual(reservation.status, ReservationStatus.DELIVERED)
        self.assertEqual(self.stock.deliveries, [(PRODUCT_ID, 8)])

    def test_TC_BUS_04_cancel_releases_reserved_stock(self):
        """TC-BUS-04 (FR-20): İptalde ayrılan miktar serbest kalır; iptal edilen rezervasyon teslim edilemez."""
        reservation = self.create_reservation(quantity=8)

        self.service.cancel(reservation.id)

        balance = self.stock.get_balance(PRODUCT_ID)
        self.assertEqual(balance.reserved, 0)
        self.assertEqual(balance.available, 10)
        self.assertEqual(reservation.status, ReservationStatus.CANCELLED)
        with self.assertRaises(ReservationError):
            self.service.deliver(reservation.id)

    def test_TC_BUS_05_invalid_input_is_rejected(self):
        """TC-BUS-05 (FR-18, NFR-03): Sıfır miktar veya boş müşteri adıyla rezervasyon oluşturulamaz."""
        with self.assertRaises(ReservationError):
            self.create_reservation(quantity=0)
        with self.assertRaises(ReservationError):
            self.create_reservation(quantity=3, customer_name="   ")

        self.assertEqual(self.stock.get_balance(PRODUCT_ID).reserved, 0)