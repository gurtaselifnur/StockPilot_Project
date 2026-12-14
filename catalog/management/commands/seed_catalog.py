from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Location, Product, Supplier

COLORS = {"Altın": "ALT", "Nikel": "NKL", "Siyah-nikel": "SNK", "Antik": "ANT"}
ALL_COLORS = list(COLORS)
THREE_COLORS = ["Altın", "Nikel", "Siyah-nikel"]

# (ad, iletişim, termin süresi iş günü) - görüşme: genelde 7 iş günü
SUPPLIERS = [
    ("Akın Metal Aksesuar", "0212 000 00 01", 7),
    ("Yıldız Toka", "0212 000 00 02", 7),
    ("Deri Sanat Aksesuar", "0212 000 00 03", 10),
    ("Ege Zincir", "0232 000 00 04", 5),
    ("Marmara Kilit", "0224 000 00 05", 7),
]

SHOE = Product.Category.SHOE_ACCESSORY
BAG = Product.Category.BAG_ACCESSORY
PAIR = Product.Unit.PAIR
PIECE = Product.Unit.PIECE

# (kod öneki, model adı, kategori, birim, minimum seviye, tedarikçi sırası, renkler)
# Görüşme: düşük maliyetli ürünlerde ~500, yüksek maliyetlilerde ~100 minimum
MODELS = [
    ("AYA-101", "Ayakkabı tokası (kare)", SHOE, PAIR, 500, 0, ALL_COLORS),
    ("AYA-102", "Ayakkabı tokası (oval)", SHOE, PAIR, 500, 0, ALL_COLORS),
    ("AYA-103", "Taşlı ayakkabı süsü", SHOE, PAIR, 100, 1, ALL_COLORS),
    ("AYA-104", "Bağcık ucu", SHOE, PAIR, 500, 1, THREE_COLORS),
    ("CNA-201", "Sap halkası (D halka)", BAG, PAIR, 500, 2, ALL_COLORS),
    ("CNA-202", "Sap bağlantı klipsi", BAG, PAIR, 500, 2, ALL_COLORS),
    ("CNA-203", "Çanta kilidi", BAG, PAIR, 100, 4, ALL_COLORS),
    ("CNA-204", "Zincir askı", BAG, PAIR, 100, 3, THREE_COLORS),
]


class Command(BaseCommand):
    help = "Katalog için örnek lokasyon, tedarikçi ve ürün verisi yükler."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset", action="store_true",
            help="Önce tüm ürünleri ve tedarikçileri siler (yalnızca geliştirme ortamında kullanın).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            Product.objects.all().delete()
            Supplier.objects.all().delete()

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