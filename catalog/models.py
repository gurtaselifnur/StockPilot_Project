from django.core.validators import MinValueValidator
from django.db import models


class Location(models.Model):
    cabinet = models.CharField("Cabinet", max_length=20)
    drawer = models.CharField("Drawer", max_length=20)

    class Meta:
        verbose_name = "Location"
        verbose_name_plural = "Locations"
        ordering = ["cabinet", "drawer"]
        constraints = [
            models.UniqueConstraint(
                fields=["cabinet", "drawer"],
                name="unique_cabinet_drawer",
                violation_error_message="This cabinet and drawer already exist.",
            )
        ]

    def __str__(self):
        return f"{self.cabinet} / {self.drawer}"


class Supplier(models.Model):
    name = models.CharField("Name", max_length=100, unique=True)
    contact_info = models.CharField("Contact info", max_length=200, blank=True)
    lead_time_days = models.PositiveIntegerField(
        "Lead time (business days)", default=7, validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "Supplier"
        verbose_name_plural = "Suppliers"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    class Category(models.TextChoices):
        SHOE_ACCESSORY = "shoe_accessory", "Shoe accessory"
        BAG_ACCESSORY = "bag_accessory", "Bag accessory"

    class Unit(models.TextChoices):
        PAIR = "pair", "Pair"
        PIECE = "piece", "Piece"

    stock_code = models.CharField("Stock code", max_length=30, unique=True)
    model_name = models.CharField("Model name", max_length=100, db_index=True)
    color = models.CharField("Color", max_length=30)
    category = models.CharField("Category", max_length=20, choices=Category.choices)
    unit = models.CharField("Unit", max_length=10, choices=Unit.choices, default=Unit.PAIR)
    min_stock_level = models.PositiveIntegerField("Minimum stock level", default=0)
    default_supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="products", verbose_name="Default supplier"
    )
    location = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="products", verbose_name="Location"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ["stock_code"]

    def __str__(self):
        return f"{self.stock_code} - {self.model_name} ({self.color})"