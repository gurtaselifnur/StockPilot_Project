from .models import AuditLog


class AuditLogListener:
    """Observer: writes an audit log record whenever stock changes (FR-04).

    The stock service does not know this class; it only publishes a StockChangedEvent.
    """

    def on_stock_changed(self, event):
        AuditLog.objects.create(
            user=event.user,
            action_type=event.change_type,
            product=event.product,
            description=(
                f'On hand: {event.on_hand}, reserved: {event.reserved}, '
                f'available: {event.available}'
            ),
        )
