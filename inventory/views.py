from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.roles import WAREHOUSE
from catalog.models import Product

from .exceptions import StockError
from .forms import IssueForm, ReceiptForm, TransferForm
from .services import StockService

service = StockService()

# Form and page title for each movement type
FORMS = {
    "receipt": (ReceiptForm, "Goods receipt"),
    "issue": (IssueForm, "Issue"),
    "transfer": (TransferForm, "Transfer"),
}


@role_required(WAREHOUSE)
def movement_create(request, pk, movement_type):
    """One view for all movement forms. The factory in the service picks the right movement."""
    product = get_object_or_404(Product, pk=pk)
    form_class, title = FORMS[movement_type]
    # Values in the address (e.g. ?receipt_quantity=90) pre-fill the form (FR-31)
    form = form_class(request.POST or None, initial=request.GET.dict())
    
    if request.method == "POST" and form.is_valid():
        try:
            service.run(movement_type, product=product, user=request.user, **form.cleaned_data)
            messages.success(request, f"{title} saved.")
            return redirect("catalog:product_detail", pk=product.pk)
        except StockError as error:
            # Show the business rule error (e.g. not enough stock) on the form
            form.add_error(None, str(error))

    return render(request, "inventory/movement_form.html", {
        "form": form, "product": product, "title": title,
    })

