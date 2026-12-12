"""
Testlerde gerçek sınıfların yerine kullanılan sahte (fake) sınıflar.

Veritabanı kullanmazlar; her şeyi bellekte tutarlar.
- FakeStockGateway: Pelin'in StockService'i yerine
- FakeReservationRepository: Django veritabanı yerine
"""
from types import SimpleNamespace

from reservations.repositories import ReservationRepository
from reservations.services import ReservationStatus
from reservations.stock_gateway import (
    InsufficientStockError,
    ReservationStockGateway,
    StockBalance,
)


class FakeStockGateway(ReservationStockGateway):

    def __init__(self):
        self._balances = {}   # ürün id -> StockBalance
        self.deliveries = []  # yapılan teslimler; testlerde kontrol etmek için

    def set_balance(self, product_id, on_hand, reserved=0):
        """Test başında bir ürünün stok durumunu ayarlar."""
        self._balances[product_id] = StockBalance(on_hand=on_hand, reserved=reserved)

    def get_balance(self, product_id):
        return self._balances[product_id]

    def reserve(self, product_id, quantity, user):
        balance = self.get_balance(product_id)
        if quantity > balance.available:
            raise InsufficientStockError(
                f"Kullanılabilir miktar yetersiz: {balance.available} adet var, "
                f"{quantity} adet istendi."
            )
        self._balances[product_id] = StockBalance(
            on_hand=balance.on_hand,
            reserved=balance.reserved + quantity,
        )

    def release(self, product_id, quantity, user):
        balance = self.get_balance(product_id)
        self._balances[product_id] = StockBalance(
            on_hand=balance.on_hand,
            reserved=balance.reserved - quantity,
        )

    def deliver(self, product_id, quantity, user):
        balance = self.get_balance(product_id)
        self._balances[product_id] = StockBalance(
            on_hand=balance.on_hand - quantity,
            reserved=balance.reserved - quantity,
        )
        self.deliveries.append((product_id, quantity))


class FakeReservationRepository(ReservationRepository):

    def __init__(self):
        self._items = {}   # rezervasyon id -> rezervasyon
        self._next_id = 1

    def create(self, **fields):
        # SimpleNamespace: alanlarına nokta ile erişilebilen basit bir nesne
        # (reservation.quantity gibi). Django modeli de aynı şekilde kullanılır.
        reservation = SimpleNamespace(id=self._next_id, **fields)
        self._items[reservation.id] = reservation
        self._next_id += 1
        return reservation

    def get(self, reservation_id):
        return self._items.get(reservation_id)

    def save(self, reservation):
        self._items[reservation.id] = reservation

    def list_active_for_product(self, product_id):
        return [
            r for r in self._items.values()
            if r.product_id == product_id and r.status == ReservationStatus.ACTIVE
        ]