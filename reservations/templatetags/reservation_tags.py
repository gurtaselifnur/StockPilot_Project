"""Template tag that shows the reservations holding a product's stock (FR-21).

Other modules' pages (product detail, issue form) only need two lines:

    {% load reservation_tags %}
    {% holding_reservations product %}

so they do not need to know how reservations are stored.
"""
from django import template

from inventory.services import StockService
from reservations.services import ReservationService

register = template.Library()


@register.inclusion_tag("reservations/holding_reservations.html")
def holding_reservations(product):
    """Active reservations of the product and the total quantity they hold."""
    reservations = list(
        ReservationService(StockService()).holding_reservations(product).order_by("delivery_date")
    )
    return {
        "reservations": reservations,
        "total_reserved": sum(r.quantity for r in reservations),
    }
