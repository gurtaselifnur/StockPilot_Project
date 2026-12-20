from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Location, Product, Supplier

# The four basic plating colors from the interview, with the short code used in stock codes
COLORS = {"Gold": "GLD", "Nickel": "NKL", "Black Nickel": "BNK", "Antique": "ANT"}
ALL_COLORS = list(COLORS)
THREE_COLORS = ["Gold", "Nickel", "Black Nickel"]

# (name, contact, lead time in business days) - interview: usually 7 business days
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

# Stock code = <model code>-<color code>, for example SB-101-GLD
#   SB = shoe buckle, SO = shoe ornament, SL = shoe lace tip
#   BR = bag ring, BC = bag clip, BL = bag lock, BS = bag strap
# (model code, model name, category, unit, minimum level, supplier index, colors)
# Interview: about 500 pairs minimum for low-cost products, about 100 for high-cost ones
MODELS = [
    ("SB-101", "Square Shoe Buckle", SHOE, PAIR, 500, 0, ALL_COLORS),
    ("SB-102", "Oval Shoe Buckle", SHOE, PAIR, 500, 0, ALL_COLORS),
    ("SO-201", "Rhinestone Shoe Ornament", SHOE, PAIR, 100, 1, ALL_COLORS),
    ("SL-301", "Metal Lace Tip", SHOE, PAIR, 500, 1, THREE_COLORS),
    ("BR-401", "D-Ring Handle Holder", BAG, PAIR, 500, 2, ALL_COLORS),
    ("BC-501", "Handle Connector Clip", BAG, PAIR, 500, 2, ALL_COLORS),
    ("BL-601", "Bag Turn Lock", BAG, PAIR, 100, 4, ALL_COLORS),
    ("BS-701", "Chain Shoulder Strap", BAG, PAIR, 100, 3, THREE_COLORS),
]


class Command(BaseCommand):
    help = "Loads sample locations, suppliers and products for the catalog."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset", action="store_true",
            help="Deletes all products and suppliers first (use only in development).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            Product.objects.all().delete()
            Supplier.objects.all().delete()

        locations = [
            Location.objects.get_or_create(cabinet=f"Cabinet {c}", drawer=f"Drawer {d}")[0]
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
            f"{len(locations)} locations, {len(suppliers)} suppliers and {count} products are ready."
        ))