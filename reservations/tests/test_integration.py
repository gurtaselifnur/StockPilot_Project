"""Integration tests: the screens, the business logic and Pelin's real StockService together."""
from datetime import date

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.models import AuditLog
from accounts.roles import MANAGER, WAREHOUSE
from catalog.models import Location, Product, Supplier
from counts.models import CountLine
from inventory.exceptions import NotEnoughStockError
from inventory.services import StockService
from reservations.models import Reservation


class ReservationAndCountIntegrationTests(TestCase):

    def setUp(self):
        """A product with 10 units received, a warehouse user and a manager."""
        supplier = Supplier.objects.create(name="Test Supplier")
        location = Location.objects.create(cabinet="Cabinet A", drawer="Drawer 1")
        self.product = Product.objects.create(
            stock_code="AYA-101-ALT", model_name="Shoe buckle", color="Gold",
            category=Product.Category.SHOE_ACCESSORY, default_supplier=supplier, location=location,
        )
        self.warehouse_user = User.objects.create_user("warehouse", password="pass12345")
        self.warehouse_user.groups.add(Group.objects.get(name=WAREHOUSE))
        self.manager = User.objects.create_user("manager", password="pass12345")
        self.manager.groups.add(Group.objects.get(name=MANAGER))

        self.stock = StockService()
        self.stock.run("receipt", product=self.product, quantity=10,
                       receipt_no="R-1", receipt_quantity=10, user=self.warehouse_user)

    def test_TC_BUS_12_reserved_stock_cannot_be_issued(self):
        """TC-BUS-12 (FR-16, FR-18, FR-21, B-10): 10 units, 8 reserved on the screen; an issue of 5 is rejected."""
        self.client.force_login(self.warehouse_user)
        response = self.client.post(reverse("reservations:reservation_create"), {
            "customer_name": "Yildiz Shoes", "product": self.product.pk,
            "quantity": 8, "delivery_date": date(2026, 12, 20),
        })
        self.assertRedirects(response, reverse("reservations:reservation_list"))

        balance = self.stock.get_balance(self.product)
        self.assertEqual((balance.on_hand, balance.reserved, balance.available()), (10, 8, 2))

        with self.assertRaises(NotEnoughStockError):
            self.stock.run("issue", product=self.product, quantity=5,
                           issue_type="retail", user=self.warehouse_user)
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 10)

        # The reservation that holds the stock is listed
        response = self.client.get(reverse("reservations:reservation_list"))
        self.assertContains(response, "Yildiz Shoes")

    def test_TC_BUS_13_approved_difference_changes_real_stock_and_audit_log(self):
        """TC-BUS-13 (FR-22, FR-24, FR-25, FR-04): a count difference approved on the screen changes the real balance and is logged."""
        self.client.force_login(self.warehouse_user)
        self.client.post(reverse("counts:count_list"), {"products": [self.product.pk]})
        line = CountLine.objects.get(product=self.product)
        self.client.post(reverse("counts:line_enter_count", args=[line.pk]), {"counted_quantity": 8})
        self.client.post(reverse("counts:line_propose", args=[line.pk]), {"reason": "sample"})
        line.refresh_from_db()
        self.assertEqual(line.status, "pending")
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 10)  # not applied before approval

        self.client.force_login(self.manager)
        self.client.post(reverse("counts:line_approve", args=[line.pk]))

        line.refresh_from_db()
        self.assertEqual(line.status, "approved")
        self.assertEqual(line.decided_by, self.manager)
        self.assertEqual(self.stock.get_balance(self.product).on_hand, 8)
        self.assertTrue(AuditLog.objects.filter(product=self.product, action_type="adjustment").exists())

    def test_TC_BUS_14_only_manager_can_open_pending_differences(self):
        """TC-BUS-14 (FR-03, FR-25): warehouse staff get 403 on the approval screen; anonymous users go to login."""
        response = self.client.get(reverse("counts:pending_list"))
        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.warehouse_user)
        self.assertEqual(self.client.get(reverse("counts:pending_list")).status_code, 403)

        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("counts:pending_list")).status_code, 200)

    def test_TC_BUS_15_delivery_on_screen_records_wholesale_issue(self):
        """TC-BUS-15 (FR-20): delivering on the screen reduces on-hand and reserved stock together."""
        reservation = Reservation.objects.create(
            customer_name="Yildiz Shoes", product=self.product, quantity=8, delivery_date=date(2026, 12, 20))
        self.stock.change_reserved(self.product, 8)

        self.client.force_login(self.warehouse_user)
        self.client.post(reverse("reservations:reservation_deliver", args=[reservation.pk]))

        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.DELIVERED)
        balance = self.stock.get_balance(self.product)
        self.assertEqual((balance.on_hand, balance.reserved), (2, 0))
