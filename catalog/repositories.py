from django.core.paginator import Paginator
from django.db.models import Count, Q

from .models import Location, Product, Supplier


class ProductRepository:
    """Ürünlere ait tüm veritabanı erişimi bu sınıftan geçer."""

    def _base_queryset(self):
        return Product.objects.select_related("location", "default_supplier")

    def get_by_id(self, product_id):
        return self._base_queryset().filter(pk=product_id).first()

    def get_by_stock_code(self, stock_code):
        """Barkod okuyucu veya elle yazılan stok koduyla tek ürün bulur (FR-08)."""
        if not stock_code:
            return None
        return self._base_queryset().filter(stock_code__iexact=stock_code.strip()).first()

    def search(self, query="", category=None, color=None, page=1, per_page=25):
        """Stok kodu, model adı, renk ve kategoriye göre arama ve sayfalama (FR-07)."""
        qs = self._base_queryset()
        query = (query or "").strip()
        if query:
            qs = qs.filter(
                Q(stock_code__icontains=query)
                | Q(model_name__icontains=query)
                | Q(color__icontains=query)
            )
        if category:
            qs = qs.filter(category=category)
        if color:
            qs = qs.filter(color__iexact=color)
        return Paginator(qs, per_page).get_page(page)

    def stock_code_exists(self, stock_code, exclude_id=None):
        qs = Product.objects.filter(stock_code__iexact=stock_code.strip())
        if exclude_id:
            qs = qs.exclude(pk=exclude_id)
        return qs.exists()

    def list_colors(self):
        return Product.objects.order_by("color").values_list("color", flat=True).distinct()

    def save(self, product):
        """Kaydetmeden önce doğrular: benzersiz stok kodu, negatif olmayan minimum seviye."""
        product.full_clean()
        product.save()
        return product


class LocationRepository:
    def list_all(self):
        return Location.objects.all()

    def list_with_product_counts(self):
        return self.list_all().annotate(product_count=Count("products"))

    def get_by_id(self, location_id):
        return Location.objects.filter(pk=location_id).first()

    def save(self, location):
        location.full_clean()
        location.save()
        return location


class SupplierRepository:
    def list_all(self):
        return Supplier.objects.all()

    def list_with_product_counts(self):
        return self.list_all().annotate(product_count=Count("products"))

    def get_by_id(self, supplier_id):
        return Supplier.objects.filter(pk=supplier_id).first()

    def save(self, supplier):
        supplier.full_clean()
        supplier.save()
        return supplier