from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Location, Product, Supplier

COLORS = {"Siyah": "SYH", "Beyaz": "BYZ", "Kahverengi": "KHV", "Bej": "BEJ"}
ALL_COLORS = list(COLORS)
BAG_COLORS = ["Siyah", "Kahverengi", "Bej"]

# (ad, iletişim, termin süresi iş günü) - görüşme: genelde 7 iş günü
SUPPLIERS = [
    ("Akın Ayakkabı", "0212 000 00 01", 7),
    ("Yıldız Kundura", "0212 000 00 02", 7),
    ("Deri Sanat Çanta", "0212 000 00 03", 10),
    ("Ege Aksesuar", "0232 000 00 04", 5),
    ("Marmara Deri", "0224 000 00 05", 7),
]

# (kod öneki, model adı, kategori, birim, minimum seviye, tedarikçi sırası, renkler)
# Görüşme: düşük maliyetli ürünlerde ~500, yüksek maliyetlilerde ~100 minimum
MODELS = [
    ("AYK-101", "Klasik Topuklu", Product.Category.SHOE, Product.Unit.PAIR, 100, 0, ALL_COLORS),
    ("AYK-102", "Babet", Product.Category.SHOE, Product.Unit.PAIR, 500, 0, ALL_COLORS),
    ("AYK-103", "Sneaker", Product.Category.SHOE, Product.Unit.PAIR, 100, 1, ALL_COLORS),
    ("AYK-104", "Sandalet", Product.Category.SHOE, Product.Unit.PAIR, 500, 1, ALL_COLORS),
    ("CNT-201", "El Çantası", Product.Category.BAG, Product.Unit.PIECE, 100, 2, BAG_COLORS),
    ("CNT-202", "Sırt Çantası", Product.Category.BAG, Product.Unit.PIECE, 100, 2, BAG_COLORS),
    ("CNT-203", "Cüzdan", Product.Category.BAG, Product.Unit.PIECE, 500, 4, BAG_COLORS),
    ("AKS-301", "Kemer", Product.Category.ACCESSORY, Product.Unit.PIECE, 500, 3, BAG_COLORS),
    ("AKS-302", "Şal", Product.Category.ACCESSORY, Product.Unit.PIECE, 100, 3, ["Siyah", "Bej"]),
]


class Command(BaseCommand):
    help = "Katalog için örnek lokasyon, tedarikçi ve ürün verisi yükler."

    @transaction.atomic
    def handle(self, *args, **options):
        locations = [
            Location.objects.get_or_create(cabinet=f"Dolap {c}", drawer=f"Çekmece {d}")[0]
            for c in "ABC"
            for d in range(1, 5)
        ]

        suppliers = [
            Supplier.objects.update_or_create(
                name=name, defaults={"contact_info": contact, "lead_time_days": lead}
            )[0]
            for name, contact, lead in SUPPLIERS
        ]

        count = 0
        for prefix, model_name, category, unit, min_level, sup_idx, colors in MODELS:
            for color in colors:
                Product.objects.update_or_create(
                    stock_code=f"{prefix}-{COLORS[color]}",
                    defaults={
                        "model_name": model_name,
                        "color": color,
                        "category": category,
                        "unit": unit,
                        "min_stock_level": min_level,
                        "default_supplier": suppliers[sup_idx],
                        "location": locations[count % len(locations)],
                    },
                )
                count += 1

        self.stdout.write(self.style.SUCCESS(
            f"{len(locations)} lokasyon, {len(suppliers)} tedarikçi, {count} ürün hazır."
        ))