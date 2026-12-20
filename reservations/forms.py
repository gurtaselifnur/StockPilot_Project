from django import forms

from catalog.models import Product


class ProductWithAvailableField(forms.ModelChoiceField):
    """Product list that also shows each product's available quantity (FR-19)."""

    def label_from_instance(self, product):
        balance = getattr(product, "balance", None)  # no balance yet = no stock movements yet
        available = balance.available() if balance else 0
        return f"{product} – available: {available}"


class ReservationForm(forms.Form):
    """Form for a new reservation (FR-18). Business rules are checked in ReservationService."""

    customer_name = forms.CharField(label="Customer (company)", max_length=100)
    product = ProductWithAvailableField(
        label="Product", queryset=Product.objects.select_related("balance").order_by("stock_code"))
    quantity = forms.IntegerField(label="Quantity", min_value=1)
    delivery_date = forms.DateField(label="Delivery date", widget=forms.DateInput(attrs={"type": "date"}))
    deposit_received = forms.BooleanField(label="Deposit received", required=False)
    note = forms.CharField(label="Note", required=False, widget=forms.Textarea(attrs={"rows": 2}))
