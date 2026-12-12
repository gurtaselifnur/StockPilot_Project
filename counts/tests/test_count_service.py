"""
Sayım ve fark onayı unit testleri.
"""
from django.test import SimpleTestCase

from counts.services import AdjustmentReason, CountService
from counts.states import CountError, CountLineStatus
from counts.tests.fakes import FakeAdjustmentStockGateway, FakeCountRepository

PRODUCT_ID = 1
MANAGER = "yonetici"


class CountServiceTests(SimpleTestCase):

    def setUp(self):
        """Her testten önce: sistemde 10 adet görünen bir ürün için sayım başlatır."""
        self.stock = FakeAdjustmentStockGateway()
        self.repository = FakeCountRepository()
        self.service = CountService(self.stock, self.repository)
        self.stock.set_on_hand(PRODUCT_ID, 10)

        session = self.service.start_count([PRODUCT_ID])
        self.line = self.repository.lines_of(session.id)[0]

    def count_and_propose(self, counted=8, reason=AdjustmentReason.SAMPLE):
        self.service.enter_count(self.line.id, counted)
        self.service.propose_adjustment(self.line.id, reason)

    def test_TC_BUS_06_difference_is_calculated(self):
        """TC-BUS-06 (FR-22): Sayılan miktar girilince fark otomatik hesaplanır."""
        self.assertEqual(self.line.recorded_quantity, 10)

        self.service.enter_count(self.line.id, 8)

        self.assertEqual(self.line.counted_quantity, 8)
        self.assertEqual(self.line.difference, -2)

    def test_TC_BUS_07_adjustment_without_reason_is_rejected(self):
        """TC-BUS-07 (FR-24): Nedeni boş düzeltme reddedilir; 'Diğer' nedeni açıklama ister."""
        self.service.enter_count(self.line.id, 8)

        with self.assertRaises(CountError):
            self.service.propose_adjustment(self.line.id, reason=None)
        with self.assertRaises(CountError):
            self.service.propose_adjustment(self.line.id, reason=AdjustmentReason.OTHER)

        self.assertEqual(self.line.status, CountLineStatus.COUNTING)

    def test_TC_BUS_08_approved_adjustment_updates_stock_once(self):
        """TC-BUS-08 (FR-25): Onaylanan fark stoğa yansır; onaylanmış fark tekrar onaylanamaz."""
        self.count_and_propose(counted=8)
        self.assertEqual(self.stock.get_on_hand(PRODUCT_ID), 10)  # onaydan önce stok değişmez

        self.service.approve(self.line.id, user=MANAGER)

        self.assertEqual(self.stock.get_on_hand(PRODUCT_ID), 8)
        self.assertEqual(self.line.status, CountLineStatus.APPROVED)
        self.assertEqual(self.line.decided_by, MANAGER)
        with self.assertRaises(CountError):
            self.service.approve(self.line.id, user=MANAGER)
        self.assertEqual(self.stock.get_on_hand(PRODUCT_ID), 8)

    def test_TC_BUS_09_rejected_adjustment_does_not_change_stock(self):
        """TC-BUS-09 (FR-25): Reddedilen fark stoğu değiştirmez ve sonradan onaylanamaz."""
        self.count_and_propose(counted=8)

        self.service.reject(self.line.id, user=MANAGER)

        self.assertEqual(self.stock.get_on_hand(PRODUCT_ID), 10)
        self.assertEqual(self.line.status, CountLineStatus.REJECTED)
        with self.assertRaises(CountError):
            self.service.approve(self.line.id, user=MANAGER)

    def test_TC_BUS_10_recount(self):
        """TC-BUS-10 (FR-23): Yeniden sayım istenebilir; öneri yapıldıktan sonra istenemez."""
        self.service.enter_count(self.line.id, 8)

        self.service.request_recount(self.line.id)
        self.assertIsNone(self.line.counted_quantity)

        self.service.enter_count(self.line.id, 10)
        self.assertEqual(self.line.difference, 0)

        with self.assertRaises(CountError):  # fark yoksa düzeltme önerilemez
            self.service.propose_adjustment(self.line.id, AdjustmentReason.SAMPLE)

        self.service.enter_count(self.line.id, 9)
        self.service.propose_adjustment(self.line.id, AdjustmentReason.LOSS)
        with self.assertRaises(CountError):
            self.service.request_recount(self.line.id)

    def test_TC_BUS_11_adjustment_history(self):
        """TC-BUS-11 (FR-26): Düzeltme geçmişi neden, fark ve onaylayan bilgisiyle listelenir."""
        self.count_and_propose(counted=8, reason=AdjustmentReason.SAMPLE)
        self.service.approve(self.line.id, user=MANAGER)

        history = self.service.adjustment_history()

        self.assertEqual(len(history), 1)
        record = history[0]
        self.assertEqual(record.recorded_quantity, 10)
        self.assertEqual(record.counted_quantity, 8)
        self.assertEqual(record.difference, -2)
        self.assertEqual(record.reason, AdjustmentReason.SAMPLE)
        self.assertEqual(record.decided_by, MANAGER)