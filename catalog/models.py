from django.core.validators import MinValueValidator
from django.db import models


class Location(models.Model):
    cabinet = models.CharField("Dolap", max_length=20)
    drawer = models.CharField("Çekmece", max_length=20)

    class Meta:
        verbose_name = "Lokasyon"
        verbose_name_plural = "Lokasyonlar"
        ordering = ["cabinet", "drawer"]
        constraints = [
                        models.UniqueConstraint(
                fields=["cabinet", "drawer"],
                name="unique_cabinet_drawer",
                violation_error_message="Bu dolap ve çekmece zaten tanımlı.",
            )
        ]

    def __str__(self):
        return f"{self.cabinet} / {self.drawer}"


class Supplier(models.Model):
    name = models.CharField("Ad", max_length=100, unique=True)
    contact_info = models.CharField("İletişim bilgisi", max_length=200, blank=True)
    lead_time_days = models.PositiveIntegerField(
        "Termin süresi (iş günü)", default=7, validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "Tedarikçi"
        verbose_name_plural = "Tedarikçiler"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    class Category(models.TextChoices):
        SHOE_ACCESSORY = "shoe_accessory", "Ayakkabı aksesuarı"
        BAG_ACCESSORY = "bag_accessory", "Çanta aksesuarı"

    class Unit(models.TextChoices):
        PAIR = "pair", "Çift"
        PIECE = "piece", "Adet"

    stock_code = models.CharField("Stok kodu", max_length=30, unique=True)
    model_name = models.CharField("Model adı", max_length=100, db_index=True)
    color = models.CharField("Renk", max_length=30)
    category = models.CharField("Kategori", max_length=20, choices=Category.choices)
    unit = models.CharField("Birim", max_length=10, choices=Unit.choices, default=Unit.PAIR)
    min_stock_level = models.PositiveIntegerField("Minimum stok seviyesi", default=0)
    default_supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="products", verbose_name="Varsayılan tedarikçi"
    )
    location = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="products", verbose_name="Lokasyon"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ürün"
        verbose_name_plural = "Ürünler"
        ordering = ["stock_code"]

    def __str__(self):
        return f"{self.stock_code} - {self.model_name} ({self.color})"