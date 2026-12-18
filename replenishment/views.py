"""Replenishment screens: suggestion list and purchase requests (FR-29, FR-30)."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.roles import PURCHASING

from .models import PurchaseRequest
from .services import ALLOWED_TRANSITIONS, ReplenishmentError, ReplenishmentService

service = ReplenishmentService()


@role_required(PURCHASING)
def suggestion_list(request):
    """Open suggestions grouped by supplier (FR-29)."""
    groups = service.open_suggestions_by_supplier()
    return render(request, "replenishment/suggestion_list.html", {"groups": groups})


@role_required(PURCHASING)
@require_POST
def create_request(request):
    """Converts the selected suggestions into a draft request with the entered quantities (FR-30)."""
    quantities = {}
    for suggestion_id in request.POST.getlist("selected"):
        quantities[suggestion_id] = request.POST.get(f"quantity_{suggestion_id}")

    try:
        purchase_request = service.convert_to_request(quantities, request.user)
    except ReplenishmentError as error:
        messages.error(request, str(error))
        return redirect("replenishment:suggestion_list")

    messages.success(request, f"Request #{purchase_request.pk} was created as a draft.")
    return redirect("replenishment:request_detail", pk=purchase_request.pk)


@role_required(PURCHASING)
def request_list(request):
    """All purchase requests, newest first."""
    purchase_requests = PurchaseRequest.objects.select_related("supplier", "created_by").order_by("-created_at")
    return render(request, "replenishment/request_list.html", {"purchase_requests": purchase_requests})


@role_required(PURCHASING)
def request_detail(request, pk):
    """Request lines and buttons for the statuses it can move to."""
    purchase_request = get_object_or_404(PurchaseRequest, pk=pk)
    labels = dict(PurchaseRequest.STATUS_CHOICES)
    next_statuses = [(status, labels[status]) for status in ALLOWED_TRANSITIONS[purchase_request.status]]
    return render(request, "replenishment/request_detail.html", {
        "purchase_request": purchase_request,
        "next_statuses": next_statuses,
    })


@role_required(PURCHASING)
@require_POST
def change_status(request, pk):
    """Changes the request status; shows an error message for a transition that is not allowed (FR-30)."""
    purchase_request = get_object_or_404(PurchaseRequest, pk=pk)
    try:
        service.change_status(purchase_request, request.POST.get("status"))
        messages.success(request, f"Request status: {purchase_request.get_status_display()}")
    except ReplenishmentError as error:
        messages.error(request, str(error))
    return redirect("replenishment:request_detail", pk=pk)
