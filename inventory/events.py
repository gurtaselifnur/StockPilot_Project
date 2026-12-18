class StockChangedEvent:
    """Stok değişince dinleyicilere gönderilen bilgi."""

    def __init__(self, product, change_type, on_hand, reserved, user):
        self.product = product
        self.change_type = change_type  # "receipt", "issue", "reservation" ...
        self.on_hand = on_hand
        self.reserved = reserved
        self.available = on_hand - reserved
        self.user = user


class StockEventPublisher:
    """Stok değişince abone olanlara haber verir.
    Denetim kaydı (accounts) ve sipariş önerisi (replenishment) modülleri buraya abone olur."""

    def __init__(self):
        self.listeners = []  # abone listesi

    def subscribe(self, listener):
        # Do not add the same kind of listener twice (Django may call ready() more than once)
        if any(type(existing) is type(listener) for existing in self.listeners):
            return
        self.listeners.append(listener)

    def publish(self, event):
        # Her aboneye olayı gönder
        for listener in self.listeners:
            listener.on_stock_changed(event)


# Projede tek bir yayıncı kullanılır
stock_events = StockEventPublisher()

