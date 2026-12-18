from django.contrib.auth.models import User
from django.test import TestCase

from catalog.models import Location, Product, Supplier
from replenishment.models import PurchaseRequest, ReplenishmentSuggestion
from replenishment.services import ReplenishmentError, ReplenishmentService
from replenishment.strategies import FixedQuantityStrategy


class ServiceTestBase(TestCase):
    """Testlerde kullanılacak ortak veriler: 2 tedarikçi, 3 ürün, 1 kullanıcı."""

    def setUp(self):
        location = Location.objects.create(cabinet="Dolap A", drawer="Çekmece 1")
        self.supplier_a = Supplier.objects.create(name="Akın Metal", lead_time_days=7)
        self.supplier_b = Supplier.objects.create(name="Yıldız Toka", lead_time_days=5)
        self.product1 = self.make_product("AYA-101-ALT", 100, self.supplier_a, location)
        self.product2 = self.make_product("AYA-102-NKL", 100, self.supplier_a, location)
        self.product3 = self.make_product("CNA-203-ANT", 100, self.supplier_b, location)
        self.user = User.objects.create_user("elif", password="Test.2026a")
        self.service = ReplenishmentService()

    def make_product(self, code, min_level, supplier, location):
        return Product.objects.create(
            stock_code=code, model_name="Toka", color="Altın",
            category=Product.Category.SHOE_ACCESSORY, unit=Product.Unit.PAIR,
            min_stock_level=min_level, default_supplier=supplier, location=location,
        )


class CreateSuggestionTests(ServiceTestBase):

    def test_tc_elf_05_below_min_creates_suggestion(self):
        """TC-ELF-05 → FR-27: kullanılabilir miktar minimumun altındaysa öneri oluşur."""
        suggestion = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.assertEqual(suggestion.suggested_quantity, 90)  # 100 + 10×7 − 80
        self.assertEqual(suggestion.supplier, self.supplier_a)
        self.assertEqual(suggestion.status, "open")

    def test_tc_elf_06_enough_stock_no_suggestion(self):
        """TC-ELF-06 → FR-27: stok minimuma eşit veya fazlaysa öneri oluşmaz."""
        self.assertIsNone(self.service.create_suggestion(self.product1, available=100, avg_daily_issue=10))
        self.assertEqual(ReplenishmentSuggestion.objects.count(), 0)

    def test_tc_elf_07_no_second_open_suggestion(self):
        """TC-ELF-07 → FR-27: aynı ürün için açık öneri varken ikinci öneri oluşmaz."""
        self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.assertIsNone(self.service.create_suggestion(self.product1, available=50, avg_daily_issue=10))
        self.assertEqual(ReplenishmentSuggestion.objects.count(), 1)

    def test_tc_elf_08_product_in_active_request_no_suggestion(self):
        """TC-ELF-08 → FR-27: ürün zaten bir talepteyse yeni öneri oluşmaz."""
        suggestion = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.service.convert_to_request({suggestion.id: 90}, self.user)
        self.assertIsNone(self.service.create_suggestion(self.product1, available=40, avg_daily_issue=10))

    def test_tc_elf_09_strategy_can_be_changed(self):
        """TC-ELF-09 → FR-28: servis başka bir stratejiyle çalıştırılınca miktar ona göre hesaplanır."""
        service = ReplenishmentService(strategy=FixedQuantityStrategy(250))
        suggestion = service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.assertEqual(suggestion.suggested_quantity, 250)


class PurchaseRequestTests(ServiceTestBase):

    def setUp(self):
        super().setUp()
        self.s1 = self.service.create_suggestion(self.product1, available=80, avg_daily_issue=10)
        self.s2 = self.service.create_suggestion(self.product2, available=50, avg_daily_issue=0)
        self.s3 = self.service.create_suggestion(self.product3, available=10, avg_daily_issue=0)

    def test_tc_elf_10_grouped_by_supplier(self):
        """TC-ELF-10 → FR-29: öneriler tedarikçiye göre gruplanır."""
        groups = self.service.open_suggestions_by_supplier()
        self.assertEqual(len(groups[self.supplier_a]), 2)
        self.assertEqual(len(groups[self.supplier_b]), 1)

    def test_tc_elf_11_convert_with_edited_quantity(self):
        """TC-ELF-11 → FR-30: öneri, miktarı değiştirilerek taslak talebe çevrilir."""
        request = self.service.convert_to_request({self.s1.id: 120, self.s2.id: 50}, self.user)
        self.assertEqual(request.status, "draft")
        self.assertEqual(request.supplier, self.supplier_a)
        self.assertEqual(request.lines.count(), 2)
        self.assertEqual(request.lines.get(product=self.product1).quantity, 120)
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.status, "converted")

    def test_tc_elf_12_invalid_quantity_rejected(self):
        """TC-ELF-12 → FR-30, NFR-03: 0, negatif veya sayı olmayan miktar reddedilir, hiçbir şey kaydedilmez."""
        for wrong_value in [0, -5, "abc"]:
            with self.assertRaises(ReplenishmentError):
                self.service.convert_to_request({self.s1.id: wrong_value}, self.user)
        self.assertEqual(PurchaseRequest.objects.count(), 0)
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.status, "open")

    def test_tc_elf_13_different_suppliers_rejected(self):
        """TC-ELF-13 → FR-29, FR-30: farklı tedarikçilerin önerileri aynı talebe giremez."""
        with self.assertRaises(ReplenishmentError):
            self.service.convert_to_request({self.s1.id: 10, self.s3.id: 10}, self.user)
        self.assertEqual(PurchaseRequest.objects.count(), 0)

    def test_tc_elf_14_status_transitions(self):
        """TC-ELF-14 → FR-30: Taslak → Gönderildi → Teslim alındı; teslim alınan talep iptal edilemez."""
        request = self.service.convert_to_request({self.s1.id: 90}, self.user)
        with self.assertRaises(ReplenishmentError):
            self.service.change_status(request, "received")  # taslaktan direkt teslim alınamaz
        self.service.change_status(request, "sent")
        self.service.change_status(request, "received")
        with self.assertRaises(ReplenishmentError):
            self.service.change_status(request, "cancelled")
        request.refresh_from_db()
        self.assertEqual(request.status, "received")


    def test_tc_elf_15_string_keys_from_form(self):
        """TC-ELF-15 → FR-30: ekrandan gelen veri metin olur ({"5": "90"}); talep yine oluşur."""
        request = self.service.convert_to_request({str(self.s1.id): "120"}, self.user)
        self.assertEqual(request.lines.get().quantity, 120)