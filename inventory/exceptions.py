class StockError(Exception):
    """Stok işlemlerindeki tüm hataların ana sınıfı."""
    pass


class NotEnoughStockError(StockError):
    """Yeterli stok yoksa fırlatılır (FR-16)."""
    pass


class ConcurrencyError(StockError):
    """Aynı anda iki işlem aynı ürünü değiştirmeye çalışırsa fırlatılır (FR-17)."""
    pass