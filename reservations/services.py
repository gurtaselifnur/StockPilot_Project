from django.db import transaction

from .exceptions import ReservationError
from .models import Reservation


class ReservationService:
    """Rezervasyon iş kuralları (FR-18, FR-20, FR-21)."""

    def __init__(self, stock_service):
        # Stok servisi dışarıdan verilir: uygulamada Pelin'in StockService'i,
        # testlerde aynı metotlara sahip sahte bir servis kullanılır.
        self.stock = stock_service

    def create(self, customer_name, product, quantity, delivery_date,
               deposit_received=False, note="", user=None):
        """FR-18: Rezervasyon oluşturur ve stoğu ayırır."""
        customer_name = (customer_name or "").strip()
        if not customer_name:
            raise ReservationError("Müşteri adı boş olamaz.")
        if quantity is None or quantity <= 0:
            raise ReservationError("Miktar sıfırdan büyük olmalıdır.")
        if delivery_date is None:
            raise ReservationError("Teslim tarihi girilmelidir.")

        with transaction.atomic():  # ya hepsi olur ya hiçbiri
            # Kullanılabilir stok yetmezse stok servisi hata fırlatır, kayıt oluşmaz
            self.stock.change_reserved(product, quantity, user)
            reservation = Reservation.objects.create(
                customer_name=customer_name,
                product=product,
                quantity=quantity,
                delivery_date=delivery_date,
                deposit_received=deposit_received,
                note=note,
                created_by=user,
            )
        return reservation

    def deliver(self, reservation, user=None):
        """FR-20: Teslim edilen rezervasyon toptan satış çıkışına dönüşür."""
        reservation.mark_delivered()  # aktif değilse hata verir
        with transaction.atomic():
            # Önce ayrılan miktar serbest bırakılır, sonra aynı miktar satış olarak düşülür
            self.stock.change_reserved(reservation.product, -reservation.quantity, user)
            self.stock.run(
                "issue",
                product=reservation.product,
                quantity=reservation.quantity,
                issue_type="wholesale",
                user=user,
                note=f"Rezervasyon teslimi: {reservation.customer_name}",
            )
            reservation.save()
        return reservation

    def cancel(self, reservation, user=None):
        """FR-20: İptal edilen rezervasyonun ayırdığı miktar serbest kalır."""
        reservation.mark_cancelled()  # aktif değilse hata verir
        with transaction.atomic():
            self.stock.change_reserved(reservation.product, -reservation.quantity, user)
            reservation.save()
        return reservation

    def holding_reservations(self, product):
        """FR-21: Ürünün stoğunu tutan aktif rezervasyonlar."""
        return Reservation.objects.filter(product=product, status=Reservation.ACTIVE)