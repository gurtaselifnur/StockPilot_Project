class StockChangedEvent:
    """Information sent to listeners when stock changes."""

    def __init__(self, product, change_type, on_hand, reserved, user):
        self.product = product
        self.change_type = change_type  # "receipt", "issue", "reservation" ...
        self.on_hand = on_hand
        self.reserved = reserved
        self.available = on_hand - reserved
        self.user = user


class StockEventPublisher:
    """Notifies subscribers when stock changes.
    The audit log (accounts) and replenishment modules subscribe here."""

    def __init__(self):
        self.listeners = []  # list of subscribers

    def subscribe(self, listener):
        # Do not add the same kind of listener twice (Django may call ready() more than once)
        if any(type(existing) is type(listener) for existing in self.listeners):
            return
        self.listeners.append(listener)

    def publish(self, event):
        # Send the event to every subscriber
        for listener in self.listeners:
            listener.on_stock_changed(event)


# A single publisher is used across the project
stock_events = StockEventPublisher()

