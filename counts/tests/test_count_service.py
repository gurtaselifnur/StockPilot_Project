from django.contrib.auth.models import User
from django.test import TestCase

from catalog.models import Location, Product, Supplier
from counts.exceptions import CountError
from counts.services import CountService
from reservations.tests.fake_stock import FakeStockService


class CountServiceTests(TestCase):

    def setUp(self):
        """Her testten önce: sistemde 10 adet görünen bir ürün için sayım başlatılır."""
        supplier = Supplier.objects.create(name="Test Tedarikçi")
        location = Location.objects.create(cabinet="Dolap A", drawer="Çekmece 1")
        self.product = Product.objects.create(
            stock_code="AYA-101-ALT", model_name="Ayakkabı tokası", color="Altın",
            category=Product.Category.SHOE_ACCESSORY, default_supplier=supplier, location=location,
        )
        self.manager = User.objects.create_user("yonetici")

        self.stock = FakeStockService()
        self.stock.set_stock(self.product, 10)
        self.service = CountService(self.stock)

        stock_count = self.service.start_count([self.product])
        self.line = stock_count.lines.first()

    def count_and_propose(self, counted=8, reason="sample"):
        self.service.enter_count(self.line, counted)
        self.service.propose_adjustment(self.line, reason)

    def test_TC_BUS_06_difference_is_calculated(self):
        """TC-BUS-06 (FR-22): Sayılan miktar girilince fark otomatik hesaplanır."""
        self.assertEqual(self.line.recorded_quantity, 10)

        self.service.enter_count(self.line, 8)

        self.assertEqual(self.line.difference, -2)

    def test_TC_BUS_07_adjustment_without_reason_is_rejected(self):
        """TC-BUS-07 (FR-24): Nedeni boş düzeltme reddedilir; 'Diğer' nedeni açıklama ister."""
        self.service.enter_count(self.line, 8)

        with self.assertRaises(CountError):
            self.service.propose_adjustment(self.line, reason="")
        with self.assertRaises(CountError):
            self.service.propose_adjustment(self.line, reason="other")

        self.assertEqual(self.line.status, "counting")

    def test_TC_BUS_08_approved_adjustment_updates_stock_once(self):
        """TC-BUS-08 (FR-25): Onaylanan fark stoğa yansır; onaylanmış fark tekrar onaylanamaz."""
        self.count_and_propose(counted=8)
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 10)  # onaydan önce değişmez

        self.service.approve(self.line, user=self.manager)

        self.assertEqual(self.stock.get_balance(self.product).on_hand, 8)
        self.assertEqual(self.line.status, "approved")
        with self.assertRaises(CountError):
            self.service.approve(self.line, user=self.manager)
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 8)

    def test_TC_BUS_09_rejected_adjustment_does_not_change_stock(self):
        """TC-BUS-09 (FR-25): Reddedilen fark stoğu değiştirmez ve sonradan onaylanamaz."""
        self.count_and_propose(counted=8)

        self.service.reject(self.line, user=self.manager)

        self.assertEqual(self.stock.get_balance(self.product).on_hand, 10)
        self.assertEqual(self.line.status, "rejected")
        with self.assertRaises(CountError):
            self.service.approve(self.line, user=self.manager)

    def test_TC_BUS_10_recount(self):
        """TC-BUS-10 (FR-23): Yeniden sayım istenebilir; öneri yapıldıktan sonra istenemez."""
        self.service.enter_count(self.line, 8)
        self.service.request_recount(self.line)
        self.assertIsNone(self.line.counted_quantity)

        self.service.enter_count(self.line, 10)
        with self.assertRaises(CountError):  # fark yoksa düzeltme önerilemez
            self.service.propose_adjustment(self.line, "sample")

        self.service.enter_count(self.line, 9)
        self.service.propose_adjustment(self.line, "loss")
        with self.assertRaises(CountError):
            self.service.request_recount(self.line)

    def test_TC_BUS_11_adjustment_history(self):
        """TC-BUS-11 (FR-26): Düzeltme geçmişi neden, fark ve onaylayan bilgisiyle listelenir."""
        self.count_and_propose(counted=8, reason="sample")
        self.service.approve(self.line, user=self.manager)

        history = list(self.service.adjustment_history())

        self.assertEqual(len(history), 1)
        record = history[0]
        self.assertEqual(record.recorded_quantity, 10)
        self.assertEqual(record.counted_quantity, 8)
        self.assertEqual(record.difference, -2)
        self.assertEqual(record.get_reason_display(), "Numune")
        self.assertEqual(record.decided_by, self.manager)