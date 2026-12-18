from django.contrib import admin

from .models import PurchaseRequest, PurchaseRequestLine, ReplenishmentSuggestion

admin.site.register(ReplenishmentSuggestion)
admin.site.register(PurchaseRequest)
admin.site.register(PurchaseRequestLine)