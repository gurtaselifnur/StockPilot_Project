from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.roles import MANAGER, WAREHOUSE
from inventory.exceptions import StockError
from inventory.services import StockService

from .exceptions import CountError
from .forms import ProposeForm, StartCountForm
from .models import CountLine, StockCount
from .services import CountService

# The views choose the real stock service and pass it to the business logic.
service = CountService(StockService())


@role_required(WAREHOUSE)
def count_list(request):
    """Count sessions and the form to start a new count (FR-22)."""
    form = StartCountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            stock_count = service.start_count(form.selected_products(), request.user)
            messages.success(request, f"Count #{stock_count.pk} was started.")
            return redirect("counts:count_detail", pk=stock_count.pk)
        except CountError as error:
            form.add_error(None, str(error))
    counts = StockCount.objects.order_by("-started_at")
    return render(request, "counts/count_list.html", {"form": form, "counts": counts})


@role_required(WAREHOUSE)
def count_detail(request, pk):
    """Lines of a count: enter quantities, request a recount, propose adjustments (FR-22 – FR-24)."""
    stock_count = get_object_or_404(StockCount, pk=pk)
    lines = stock_count.lines.select_related("product").order_by("product__stock_code")
    return render(request, "counts/count_detail.html", {
        "stock_count": stock_count, "lines": lines, "propose_form": ProposeForm(),
    })


def _line_action(request, pk, action, success_message):
    """Runs one action on a count line and shows the result as a message."""
    line = get_object_or_404(CountLine, pk=pk)
    try:
        action(line)
        messages.success(request, success_message.format(code=line.product.stock_code))
    except (CountError, StockError) as error:
        messages.error(request, f"{line.product.stock_code}: {error}")
    return line


@role_required(WAREHOUSE)
@require_POST
def line_enter_count(request, pk):
    def action(line):
        try:
            counted = int(request.POST.get("counted_quantity", ""))
        except ValueError:
            raise CountError("The counted quantity must be a whole number.")
        service.enter_count(line, counted)
    line = _line_action(request, pk, action, "{code}: counted quantity saved.")
    return redirect("counts:count_detail", pk=line.stock_count_id)


@role_required(WAREHOUSE)
@require_POST
def line_recount(request, pk):
    line = _line_action(request, pk, service.request_recount, "{code}: recount requested.")
    return redirect("counts:count_detail", pk=line.stock_count_id)


@role_required(WAREHOUSE)
@require_POST
def line_propose(request, pk):
    def action(line):
        service.propose_adjustment(line, request.POST.get("reason", ""),
                                   request.POST.get("explanation", ""), request.user)
    line = _line_action(request, pk, action, "{code}: adjustment proposed, waiting for approval.")
    return redirect("counts:count_detail", pk=line.stock_count_id)


@role_required(MANAGER)
def pending_list(request):
    """Proposed adjustments waiting for the Manager (FR-25)."""
    lines = CountLine.objects.filter(status="pending").select_related("product", "proposed_by")
    return render(request, "counts/pending_list.html", {"lines": lines})


@role_required(MANAGER)
@require_POST
def line_approve(request, pk):
    _line_action(request, pk, lambda line: service.approve(line, request.user),
                 "{code}: difference approved and applied to stock.")
    return redirect("counts:pending_list")


@role_required(MANAGER)
@require_POST
def line_reject(request, pk):
    _line_action(request, pk, lambda line: service.reject(line, request.user),
                 "{code}: difference rejected, stock unchanged.")
    return redirect("counts:pending_list")


@role_required(MANAGER)
def adjustment_history(request):
    """All proposed, approved and rejected adjustments (FR-26)."""
    lines = (service.adjustment_history()
             .select_related("product", "proposed_by", "decided_by")
             .order_by("-decided_at", "-id"))
    return render(request, "counts/adjustment_history.html", {"lines": lines})
