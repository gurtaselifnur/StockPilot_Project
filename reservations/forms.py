from django import forms

from catalog.models import Product


class ReservationForm(forms.Form):
    """Form for a new reservation (FR-18). Business rules are checked in ReservationService."""

    customer_name = forms.CharField(label="Customer (company)", max_length=100)
    product = forms.ModelChoiceField(label="Product", queryset=Product.objects.all())
    quantity = forms.IntegerField(label="Quantity", min_value=1)
    delivery_date = forms.DateField(label="Delivery date", widget=forms.DateInput(attrs={"type": "date"}))
    deposit_received = forms.BooleanField(label="Deposit received", required=False)
    note = forms.CharField(label="Note", required=False, widget=forms.Textarea(attrs={"rows": 2}))
