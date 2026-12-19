from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.roles import WAREHOUSE
from inventory.exceptions import StockError
from inventory.services import StockService

from .exceptions import ReservationError
from .forms import ReservationForm
from .models import Reservation
from .services import ReservationService

# The views are where the real stock service is chosen and passed to the business
# logic (the services themselves only know the StockServicePort interface).
service = ReservationService(StockService())


@role_required(WAREHOUSE)
def reservation_list(request):
    """Active reservations by delivery date, and the latest closed ones (FR-18, FR-20)."""
    active = Reservation.objects.filter(status=Reservation.ACTIVE).select_related("product")
    closed = (Reservation.objects.exclude(status=Reservation.ACTIVE)
              .select_related("product").order_by("-created_at")[:20])
    return render(request, "reservations/reservation_list.html", {"active": active, "closed": closed})


@role_required(WAREHOUSE)
def reservation_create(request):
    """New reservation form (FR-18). Stock errors are shown on the form."""
    form = ReservationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            reservation = service.create(user=request.user, **form.cleaned_data)
            messages.success(request, f"Reservation for {reservation.customer_name} was created.")
            return redirect("reservations:reservation_list")
        except (ReservationError, StockError) as error:
            form.add_error(None, str(error))
    return render(request, "reservations/reservation_form.html", {"form": form})


@role_required(WAREHOUSE)
@require_POST
def reservation_deliver(request, pk):
    """FR-20: the reservation becomes a wholesale issue."""
    reservation = get_object_or_404(Reservation, pk=pk)
    try:
        service.deliver(reservation, request.user)
        messages.success(request, f"Reservation for {reservation.customer_name} was delivered.")
    except (ReservationError, StockError) as error:
        messages.error(request, str(error))
    return redirect("reservations:reservation_list")


@role_required(WAREHOUSE)
@require_POST
def reservation_cancel(request, pk):
    """FR-20: the reserved quantity is released."""
    reservation = get_object_or_404(Reservation, pk=pk)
    try:
        service.cancel(reservation, request.user)
        messages.success(request, f"Reservation for {reservation.customer_name} was cancelled.")
    except (ReservationError, StockError) as error:
        messages.error(request, str(error))
    return redirect("reservations:reservation_list")
