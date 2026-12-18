from django.apps import AppConfig


class ReplenishmentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'replenishment'

    def ready(self):
        # When the app starts, subscribe to stock events (Observer)
        from inventory.events import stock_events

        from .listeners import ReplenishmentListener

        stock_events.subscribe(ReplenishmentListener())
