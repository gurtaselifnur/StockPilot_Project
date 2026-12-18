from .services import ReplenishmentService


class ReplenishmentListener:
    """Observer: checks the product whenever its stock changes (FR-27).

    The stock service does not know this class; it only publishes a StockChangedEvent.
    """

    def __init__(self):
        self.service = ReplenishmentService()

    def on_stock_changed(self, event):
        average = self.service.average_daily_issue(event.product)
        self.service.create_suggestion(event.product, event.available, average)
