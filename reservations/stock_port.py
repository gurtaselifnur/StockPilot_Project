from abc import ABC, abstractmethod


class StockServicePort(ABC):
    """The interface that the reservations and counts modules expect from the stock module.

    ReservationService and CountService depend only on this interface, not on a concrete
    class (Dependency Inversion). In the application Pelin's StockService is used;
    in the tests FakeStockService is used. Both provide these three methods.
    """

    @abstractmethod
    def get_balance(self, product):
        """Returns the product's balance (on_hand, reserved, available())."""

    @abstractmethod
    def change_reserved(self, product, amount, user=None):
        """Increases (+) or decreases (-) the reserved quantity."""

    @abstractmethod
    def run(self, movement_type, **data):
        """Records a stock movement, e.g. "issue" or "adjustment"."""
