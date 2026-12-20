import time

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.roles import PURCHASING, WAREHOUSE
from catalog.forms import ProductForm
from catalog.models import Location, Product, Supplier
from catalog.repositories import LocationRepository, ProductRepository, SupplierRepository


class CatalogTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.supplier = Supplier.objects.create(name="Test Tedarikçi", lead_time_days=7)
        cls.location = Location.objects.create(cabinet="Dolap A", drawer="Çekmece 1")

    def setUp(self):
        self.repo = ProductRepository()

    def make_product(self, **kwargs):
        data = {
            "stock_code": "AYA-101-ALT",
            "model_name": "Ayakkabı tokası (kare)",
            "color": "Altın",
            "category": Product.Category.SHOE_ACCESSORY,
            "unit": Product.Unit.PAIR,
            "min_stock_level": 500,
            "default_supplier": self.supplier,
            "location": self.location,
        }
        data.update(kwargs)
        return Product(**data)

    def login_as(self, role, username):
        user = get_user_model().objects.create_user(username=username, password="test-pass-123")
        user.groups.add(Group.objects.get(name=role))
        self.client.force_login(user)
        return user


class ProductValidationTests(CatalogTestBase):
    """Unit testleri"""

    def test_tc_sev_01_duplicate_stock_code_rejected(self):
        """TC-SEV-01 → FR-06: Aynı stok koduyla ikinci ürün eklenemez."""
        self.repo.save(self.make_product())
        with self.assertRaises(ValidationError):
            self.repo.save(self.make_product(model_name="Başka ürün"))
        self.assertEqual(Product.objects.count(), 1)

    def test_tc_sev_02_negative_min_level_rejected(self):
        """TC-SEV-02 → FR-11: Negatif minimum stok seviyesi reddedilir."""
        with self.assertRaises(ValidationError):
            self.repo.save(self.make_product(min_stock_level=-5))
        self.assertFalse(Product.objects.exists())

    def test_tc_sev_03_stock_code_case_insensitive_in_form(self):
        """TC-SEV-03 → FR-06: Küçük harfle yazılan mevcut stok kodu da reddedilir."""
        self.repo.save(self.make_product())
        form = ProductForm(data={
            "stock_code": " aya-101-alt ",
            "model_name": "Kopya",
            "color": "Altın",
            "category": Product.Category.SHOE_ACCESSORY,
            "unit": Product.Unit.PAIR,
            "min_stock_level": 100,
            "default_supplier": self.supplier.pk,
            "location": self.location.pk,
        })
        self.assertFalse(form.is_valid())
        self.assertIn("stock_code", form.errors)


class ProductSearchIntegrationTests(CatalogTestBase):
    """Integration testleri: form → veritabanı → arama ekranı"""

    def setUp(self):
        super().setUp()
        self.login_as(PURCHASING, "satinalma")

    def test_tc_sev_04_create_then_find_by_code_and_name(self):
        """TC-SEV-04 → FR-06, FR-07, FR-08: Eklenen ürün stok kodu ve model adıyla bulunur."""
        response = self.client.post(reverse("catalog:product_create"), {
            "stock_code": "CNA-201-NKL",
            "model_name": "Sap halkası (D halka)",
            "color": "Nikel",
            "category": Product.Category.BAG_ACCESSORY,
            "unit": Product.Unit.PAIR,
            "min_stock_level": 500,
            "default_supplier": self.supplier.pk,
            "location": self.location.pk,
        })
        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(stock_code="CNA-201-NKL")

        by_code = self.client.get(reverse("catalog:product_list"), {"q": "CNA-201"})
        self.assertContains(by_code, "CNA-201-NKL")

        by_name = self.client.get(reverse("catalog:product_list"), {"q": "halka"})
        self.assertContains(by_name, "CNA-201-NKL")

        by_barcode = self.client.get(reverse("catalog:product_lookup"), {"code": "cna-201-nkl"})
        self.assertRedirects(by_barcode, reverse("catalog:product_detail", args=[product.pk]))

    def test_tc_sev_05_unknown_barcode_shows_message(self):
        """TC-SEV-05 → FR-08: Olmayan stok koduyla arama listeye döner ve uyarı verir."""
        response = self.client.get(reverse("catalog:product_lookup"), {"code": "YOK-999"}, follow=True)
        self.assertContains(response, "No product found")


class SearchPerformanceTests(CatalogTestBase):
    """NFR-01: 3000 kayıtta arama 1 saniyenin altında"""

    def setUp(self):
        super().setUp()
        self.login_as(PURCHASING, "satinalma")

    def test_tc_sev_06_search_under_one_second_with_3000_products(self):
        """TC-SEV-06 → NFR-01"""
        colors = ["Altın", "Nikel", "Siyah-nikel", "Antik"]
        Product.objects.bulk_create([
            Product(
                stock_code=f"PRF-{i:04d}",
                model_name=f"Model {i}",
                color=colors[i % 4],
                category=Product.Category.BAG_ACCESSORY,
                unit=Product.Unit.PAIR,
                min_stock_level=100,
                default_supplier=self.supplier,
                location=self.location,
            )
            for i in range(3000)
        ])
        self.assertEqual(Product.objects.count(), 3000)

        start = time.perf_counter()
        response = self.client.get(reverse("catalog:product_list"), {"q": "Model 29"})
        elapsed = time.perf_counter() - start

        self.assertEqual(response.status_code, 200)
        # "Model 29" → 29, 290–299, 2900–2999 = 111 ürün
        self.assertEqual(response.context["page_obj"].paginator.count, 111)
        self.assertLess(elapsed, 1.0, f"Arama {elapsed:.3f} sn sürdü")

        start = time.perf_counter()
        product = self.repo.get_by_stock_code("PRF-2999")
        elapsed = time.perf_counter() - start
        self.assertIsNotNone(product)
        self.assertLess(elapsed, 1.0)


class AuthorizationTests(CatalogTestBase):
    """Yetki testleri: rol bazlı erişim"""

    def test_tc_sev_07_anonymous_user_redirected_to_login(self):
        """TC-SEV-07 → FR-03: Giriş yapmamış kullanıcı ürün listesini göremez."""
        response = self.client.get(reverse("catalog:product_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_tc_sev_08_warehouse_cannot_create_product(self):
        """TC-SEV-08 → FR-03: Depo Personeli ürün ekleyemez (403)."""
        self.login_as(WAREHOUSE, "depo")
        response = self.client.post(reverse("catalog:product_create"), {
            "stock_code": "CNA-999-ALT",
            "model_name": "Yetkisiz ürün",
            "color": "Altın",
            "category": Product.Category.BAG_ACCESSORY,
            "unit": Product.Unit.PAIR,
            "min_stock_level": 100,
            "default_supplier": self.supplier.pk,
            "location": self.location.pk,
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Product.objects.exists())

    def test_tc_sev_09_warehouse_can_search_and_see_locations(self):
        """TC-SEV-09 → FR-02, FR-07, FR-09: Depo Personeli ürün arar ve lokasyonları görür."""
        self.login_as(WAREHOUSE, "depo")
        self.assertEqual(self.client.get(reverse("catalog:product_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("catalog:location_list")).status_code, 200)

class LocationTests(CatalogTestBase):
    """FR-09: Dolap / çekmece lokasyonları"""

    def test_tc_sev_10_duplicate_cabinet_drawer_rejected(self):
        """TC-SEV-10 → FR-09: Aynı dolap ve çekmece ikinci kez tanımlanamaz."""
        repo = LocationRepository()
        with self.assertRaises(ValidationError):
            repo.save(Location(cabinet="Dolap A", drawer="Çekmece 1"))
        self.assertEqual(Location.objects.count(), 1)

        # Aynı dolapta farklı çekmece eklenebilir
        repo.save(Location(cabinet="Dolap A", drawer="Çekmece 2"))
        self.assertEqual(Location.objects.count(), 2)

    def test_tc_sev_11_warehouse_adds_location_and_sees_product_count(self):
        """TC-SEV-11 → FR-09: Depo Personeli lokasyon ekler, listede ürün sayısı görünür."""
        self.login_as(WAREHOUSE, "depo")
        response = self.client.post(
            reverse("catalog:location_list"), {"cabinet": "Dolap B", "drawer": "Çekmece 3"}
        )
        self.assertRedirects(response, reverse("catalog:location_list"))
        location = Location.objects.get(cabinet="Dolap B", drawer="Çekmece 3")

        self.repo.save(self.make_product(location=location))

        listing = self.client.get(reverse("catalog:location_list"))
        row = next(loc for loc in listing.context["locations"] if loc.pk == location.pk)
        self.assertEqual(row.product_count, 1)


class SupplierTests(CatalogTestBase):
    """FR-10: Tedarikçi kaydı ve termin süresi"""

    def test_tc_sev_12_lead_time_must_be_at_least_one_day(self):
        """TC-SEV-12 → FR-10: Termin süresi 0 gün olamaz."""
        with self.assertRaises(ValidationError):
            SupplierRepository().save(Supplier(name="Hatalı Tedarikçi", lead_time_days=0))
        self.assertFalse(Supplier.objects.filter(name="Hatalı Tedarikçi").exists())

    def test_tc_sev_13_purchasing_creates_supplier_and_updates_lead_time(self):
        """TC-SEV-13 → FR-10: Satın Alma Sorumlusu tedarikçi ekler ve termin süresini günceller."""
        self.login_as(PURCHASING, "satinalma")
        data = {"name": "Metal Aksesuar Ltd.", "contact_info": "0212 000 00 00", "lead_time_days": 10}
        response = self.client.post(reverse("catalog:supplier_create"), data)
        self.assertRedirects(response, reverse("catalog:supplier_list"))
        supplier = Supplier.objects.get(name="Metal Aksesuar Ltd.")
        self.assertEqual(supplier.lead_time_days, 10)

        data["lead_time_days"] = 14
        response = self.client.post(reverse("catalog:supplier_update", args=[supplier.pk]), data)
        self.assertRedirects(response, reverse("catalog:supplier_list"))
        supplier.refresh_from_db()
        self.assertEqual(supplier.lead_time_days, 14)

        self.assertContains(self.client.get(reverse("catalog:supplier_list")), "Metal Aksesuar Ltd.")