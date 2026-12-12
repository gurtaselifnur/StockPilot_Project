"""
Rezervasyon iş kuralları (FR-18, FR-20, FR-21).

Bu sınıf ne veritabanını ne de stok modülünün iç yapısını tanır;
yalnızca iki arayüzle çalışır: ReservationStockGateway ve ReservationRepository.
"""
from reservations.repositories import ReservationRepository
from reservations.stock_gateway import ReservationStockGateway


class ReservationStatus:
    ACTIVE = "ACTIVE"          # Aktif: stok bu müşteri için ayrılmış
    DELIVERED = "DELIVERED"    # Teslim edildi: satış çıkışına dönüştü
    CANCELLED = "CANCELLED"    # İptal: ayrılan miktar serbest bırakıldı

    LABELS = {
        ACTIVE: "Aktif",
        DELIVERED: "Teslim edildi",
        CANCELLED: "İptal",
    }


class ReservationError(Exception):
    """Bir rezervasyon kuralı ihlal edildiğinde fırlatılır."""


class ReservationService:

    def __init__(self, stock: ReservationStockGateway, repository: ReservationRepository):
        self._stock = stock
        self._repository = repository

    def create(self, *, customer_name, product_id, quantity, delivery_date,
               deposit_received=False, note="", user=None):
        """FR-18: Müşteri (firma) adına rezervasyon oluşturur ve stoğu ayırır."""
        customer_name = (customer_name or "").strip()
        if not customer_name:
            raise ReservationError("Müşteri adı boş olamaz.")
        if quantity is None or quantity <= 0:
            raise ReservationError("Miktar sıfırdan büyük olmalıdır.")
        if delivery_date is None:
            raise ReservationError("Teslim tarihi girilmelidir.")

        # Kullanılabilir miktar yetmezse InsufficientStockError fırlar
        # ve aşağıdaki kayıt hiç oluşturulmaz.
        self._stock.reserve(product_id, quantity, user)

        return self._repository.create(
            customer_name=customer_name,
            product_id=product_id,
            quantity=quantity,
            delivery_date=delivery_date,
            deposit_received=deposit_received,
            note=note,
            status=ReservationStatus.ACTIVE,
            created_by=user,
        )

    def deliver(self, reservation_id, user=None):
        """FR-20: Teslim edilen rezervasyon toptan satış çıkışına dönüşür."""
        reservation = self._get_active(reservation_id)
        self._stock.deliver(reservation.product_id, reservation.quantity, user)
        reservation.status = ReservationStatus.DELIVERED
        self._repository.save(reservation)
        return reservation

    def cancel(self, reservation_id, user=None):
        """FR-20: İptal edilen rezervasyonun ayırdığı miktar serbest kalır."""
        reservation = self._get_active(reservation_id)
        self._stock.release(reservation.product_id, reservation.quantity, user)
        reservation.status = ReservationStatus.CANCELLED
        self._repository.save(reservation)
        return reservation

    def holding_reservations(self, product_id):
        """FR-21: Ürünün stoğunu tutan aktif rezervasyonları döndürür."""
        return self._repository.list_active_for_product(product_id)

    def _get_active(self, reservation_id):
        reservation = self._repository.get(reservation_id)
        if reservation is None:
            raise ReservationError("Rezervasyon bulunamadı.")
        if reservation.status != ReservationStatus.ACTIVE:
            raise ReservationError(
                "Yalnızca aktif bir rezervasyon teslim edilebilir veya iptal edilebilir."
            )
        return reservation