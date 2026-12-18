from django.db import transaction
from django.db.models import F

from .events import StockChangedEvent, stock_events
from .exceptions import ConcurrencyError, NotEnoughStockError
from .models import StockBalance, StockMovement
from .movements import MovementFactory

class StockService:
    """The only place where stock is changed (FR-15)."""

    def get_balance(self, product):
        # Create the balance with 0 if the product has none yet
        balance, created = StockBalance.objects.get_or_create(product=product)
        return balance

    def get_history(self, product):
        return StockMovement.objects.filter(product=product)

    def run(self, movement_type, **data):
        """Every stock movement goes through here.
        Example: service.run("issue", product=p, quantity=3, issue_type="retail", user=u)"""

        movement = MovementFactory.create(movement_type, **data)  # the factory creates the right object

        with transaction.atomic():  # either everything happens or nothing does
            balance = self.get_balance(movement.product)
            movement.validate(balance)  # each type checks its own rules

            new_on_hand = balance.on_hand + movement.change()
            if new_on_hand < balance.reserved:
                raise NotEnoughStockError("Not enough stock.")

            self.save_balance(balance, new_on_hand, balance.reserved)
            record = movement.create_record()
            record.save()
            movement.after_save()

            # Tell subscribers that the stock has changed
            stock_events.publish(StockChangedEvent(
                movement.product, movement_type, balance.on_hand, balance.reserved, movement.user))
        return record

    def change_reserved(self, product, amount, user=None):
        """Reservation (used by the reservations module): + to reserve, - to release."""
        with transaction.atomic():
            balance = self.get_balance(product)
            new_reserved = balance.reserved + amount
            if new_reserved < 0 or new_reserved > balance.on_hand:
                raise NotEnoughStockError("Not enough available stock.")

            self.save_balance(balance, balance.on_hand, new_reserved)
            stock_events.publish(StockChangedEvent(
                product, "reservation", balance.on_hand, balance.reserved, user))

    def save_balance(self, balance, on_hand, reserved):
        # Optimistic locking (FR-17): update only if the version we read is still the same
        updated = StockBalance.objects.filter(id=balance.id, version=balance.version).update(
            on_hand=on_hand, reserved=reserved, version=F("version") + 1)

        if updated == 0:  # another operation changed the balance in the meantime
            raise ConcurrencyError("Another operation was made at the same time. Please try again.")

        balance.on_hand = on_hand
        balance.reserved = reserved
        balance.version += 1

