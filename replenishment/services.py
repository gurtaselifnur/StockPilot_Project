"""Stok yenileme iş kuralları: öneri oluşturma, gruplama, talebe çevirme (FR-27..FR-30)."""
from django.db import transaction

from .models import PurchaseRequest, PurchaseRequestLine, ReplenishmentSuggestion
from .strategies import LeadTimeStrategy


class ReplenishmentError(Exception):
    """Kullanıcıya gösterilecek iş kuralı hatası."""


# Talep durumları arasında izin verilen geçişler (FR-30).
# Teslim alınan veya iptal edilen talep artık değiştirilemez.
ALLOWED_TRANSITIONS = {
    "draft": ["sent", "cancelled"],
    "sent": ["received", "cancelled"],
    "received": [],
    "cancelled": [],
}


class ReplenishmentService:

    def __init__(self, strategy=None):
        # Hangi hesaplama yöntemi kullanılacağı dışarıdan verilir (Strategy deseni).
        self.strategy = strategy or LeadTimeStrategy()

    def create_suggestion(self, product, available, avg_daily_issue):
        """Ürün minimum seviyenin altındaysa öneri oluşturur, değilse None döndürür (FR-27)."""
        if product.min_stock_level == 0:
            return None  # minimum seviyesi tanımlanmamış ürün izlenmez
        if available >= product.min_stock_level:
            return None  # stok yeterli

        # Ürün için zaten açık bir öneri varsa ikincisi oluşmaz.
        if ReplenishmentSuggestion.objects.filter(product=product, status="open").exists():
            return None

        # Ürün zaten taslak veya gönderilmiş bir talepteyse yeni öneri gereksizdir.
        if PurchaseRequestLine.objects.filter(
            product=product, request__status__in=["draft", "sent"]
        ).exists():
            return None

        supplier = product.default_supplier
        quantity = self.strategy.calculate(
            product.min_stock_level, available, avg_daily_issue, supplier.lead_time_days
        )
        if quantity <= 0:
            return None

        return ReplenishmentSuggestion.objects.create(
            product=product, supplier=supplier, suggested_quantity=quantity
        )

    def open_suggestions_by_supplier(self):
        """Açık önerileri tedarikçiye göre gruplar (FR-29): {tedarikçi: [öneri, ...]}"""
        groups = {}
        suggestions = ReplenishmentSuggestion.objects.filter(status="open").select_related(
            "product", "supplier"
        )
        for suggestion in suggestions:
            groups.setdefault(suggestion.supplier, []).append(suggestion)
        return groups

    @transaction.atomic
    def convert_to_request(self, quantities, user):
        """Seçilen önerileri tek bir taslak talebe çevirir (FR-30).

        quantities: {öneri_id: miktar}. Kullanıcı önerilen miktarı değiştirebilir.
        Hata olursa hiçbir şey kaydedilmez (transaction.atomic).
        """
        if not quantities:
            raise ReplenishmentError("En az bir öneri seçmelisiniz.")
        

        # Ekrandan gelen form verisinde anahtarlar metindir ("5"); sayıya çevir.
        try:
            quantities = {int(key): value for key, value in quantities.items()}
        except ValueError:
            raise ReplenishmentError("Geçersiz öneri seçimi.")

        # Önce tüm miktarları kontrol et; biri hatalıysa hiçbir şey oluşturulmaz.
        checked = {}
        for suggestion_id, value in quantities.items():
            checked[suggestion_id] = self._check_quantity(value)

        suggestions = list(
            ReplenishmentSuggestion.objects.filter(id__in=quantities.keys(), status="open")
        )
        if len(suggestions) != len(quantities):
            raise ReplenishmentError("Seçilen önerilerden biri bulunamadı veya zaten talebe çevrilmiş.")

        suppliers = {suggestion.supplier_id for suggestion in suggestions}
        if len(suppliers) > 1:
            raise ReplenishmentError("Bir talepte yalnızca tek tedarikçinin ürünleri olabilir.")

        request = PurchaseRequest.objects.create(supplier=suggestions[0].supplier, created_by=user)
        for suggestion in suggestions:
            PurchaseRequestLine.objects.create(
                request=request, product=suggestion.product, quantity=checked[suggestion.id]
            )
            suggestion.status = "converted"
            suggestion.save()
        return request

    def change_status(self, request, new_status):
        """Talebin durumunu değiştirir; izin verilmeyen geçişi reddeder (FR-30)."""
        if new_status not in ALLOWED_TRANSITIONS[request.status]:
            raise ReplenishmentError(
                f"'{request.get_status_display()}' durumundaki talebin durumu bu şekilde değiştirilemez."
            )
        request.status = new_status
        request.save()
        return request

    def _check_quantity(self, value):
        """Miktar 1 veya daha büyük bir tam sayı olmalıdır (NFR-03)."""
        try:
            quantity = int(value)
        except (TypeError, ValueError):
            raise ReplenishmentError("Miktar tam sayı olmalıdır.")
        if quantity < 1:
            raise ReplenishmentError("Miktar en az 1 olmalıdır.")
        return quantity