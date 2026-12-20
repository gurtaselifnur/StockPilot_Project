class StockError(Exception):
    """Base class for all stock errors."""
    pass


class NotEnoughStockError(StockError):
    """Raised when there is not enough stock (FR-16)."""
    pass


class ConcurrencyError(StockError):
    """Raised when two operations try to change the same product at the same time (FR-17)."""
    pass

