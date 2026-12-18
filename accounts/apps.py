from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        # When the app starts, subscribe the audit log to stock events (Observer)
        from inventory.events import stock_events

        from .listeners import AuditLogListener

        stock_events.subscribe(AuditLogListener())
