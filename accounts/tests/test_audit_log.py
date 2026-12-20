from django.apps import apps
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.listeners import AuditLogListener
from accounts.models import AuditLog
from accounts.roles import MANAGER, WAREHOUSE
from catalog.models import Location, Product, Supplier
from inventory.events import StockChangedEvent
from inventory.services import StockService


class AuditLogTestBase(TestCase):
    def setUp(self):
        supplier = Supplier.objects.create(name='Test Supplier', lead_time_days=7)
        location = Location.objects.create(cabinet='Cabinet A', drawer='Drawer 1')
        self.product = Product.objects.create(
            stock_code='AYA-101-ALT',
            model_name='Shoe buckle (square)',
            color='Gold',
            category=Product.Category.SHOE_ACCESSORY,
            unit=Product.Unit.PAIR,
            min_stock_level=500,
            default_supplier=supplier,
            location=location,
        )
        self.user = User.objects.create_user('depo1', password='Stok.2026a')
        self.user.groups.add(Group.objects.get(name=WAREHOUSE))

    def receive_goods(self):
        StockService().run(
            'receipt', product=self.product, quantity=5,
            receipt_no='F-001', receipt_quantity=5, user=self.user,
        )


class AuditLogListenerTests(AuditLogTestBase):
    """TC-ARZ-02 (Unit): a StockChangedEvent creates an audit log record."""

    def test_event_creates_one_record(self):
        event = StockChangedEvent(self.product, 'receipt', on_hand=15, reserved=3, user=self.user)

        AuditLogListener().on_stock_changed(event)

        self.assertEqual(AuditLog.objects.count(), 1)
        log = AuditLog.objects.get()
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.action_type, 'receipt')
        self.assertEqual(log.product, self.product)
        self.assertIsNotNone(log.created_at)


class AuditLogIntegrationTests(AuditLogTestBase):
    """Stock service -> event -> listener -> database (Integration)."""

    def test_goods_receipt_creates_audit_log(self):
        """TC-ARZ-06 -> FR-04"""
        self.receive_goods()

        log = AuditLog.objects.get()
        self.assertEqual(log.action_type, 'receipt')
        self.assertEqual(log.user, self.user)

    def test_manager_sees_records_in_list(self):
        """TC-ARZ-07 -> FR-04, FR-03"""
        self.receive_goods()
        manager = User.objects.create_user('yonetici1', password='Stok.2026a')
        manager.groups.add(Group.objects.get(name=MANAGER))
        self.client.force_login(manager)

        response = self.client.get(reverse('accounts:audit_log_list'))

        self.assertContains(response, 'AYA-101-ALT')
        self.assertContains(response, 'Goods receipt')

    def test_listener_is_subscribed_only_once(self):
        """TC-ARZ-08 -> FR-04: calling ready() again must not create duplicate records."""
        apps.get_app_config('accounts').ready()

        self.receive_goods()

        self.assertEqual(AuditLog.objects.count(), 1)
