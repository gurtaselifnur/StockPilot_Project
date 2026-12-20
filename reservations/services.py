from django.db import transaction

from .exceptions import ReservationError
from .models import Reservation
from .stock_port import StockServicePort


class ReservationService:
    """Business rules for reservations (FR-18, FR-20, FR-21)."""

    def __init__(self, stock_service: StockServicePort):
        # The stock service is passed in from outside (Dependency Inversion):
        # Pelin's StockService in the application, FakeStockService in the tests.
        self.stock = stock_service

    def create(self, customer_name, product, quantity, delivery_date,
               deposit_received=False, note="", user=None):
        """FR-18: Creates a reservation and sets the stock aside."""
        customer_name = (customer_name or "").strip()
        if not customer_name:
            raise ReservationError("Customer name cannot be empty.")
        if quantity is None or quantity <= 0:
            raise ReservationError("Quantity must be greater than zero.")
        if delivery_date is None:
            raise ReservationError("Delivery date is required.")

        with transaction.atomic():  # either everything happens or nothing does
            # If the available stock is not enough, the stock service raises an error
            # and the reservation is not created.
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
        """FR-20: A delivered reservation becomes a wholesale issue."""
        with transaction.atomic():
            reservation.mark_delivered()  # raises an error if not active
            # First the reserved quantity is released, then the same quantity is issued as a sale
            self.stock.change_reserved(reservation.product, -reservation.quantity, user)
            self.stock.run(
                "issue",
                product=reservation.product,
                quantity=reservation.quantity,
                issue_type="wholesale",
                user=user,
                note=f"Reservation delivered: {reservation.customer_name}",
            )
            reservation.save()
        return reservation

    def cancel(self, reservation, user=None):
        """FR-20: The quantity of a cancelled reservation is released."""
        with transaction.atomic():
            reservation.mark_cancelled()  # raises an error if not active
            self.stock.change_reserved(reservation.product, -reservation.quantity, user)
            reservation.save()
        return reservation

    def holding_reservations(self, product):
        """FR-21: Active reservations that hold the product's stock."""
        return Reservation.objects.filter(product=product, status=Reservation.ACTIVE)
