from django import forms

from catalog.models import Location
from .models import StockMovement


class ReceiptForm(forms.Form):
    """Goods receipt form (FR-12): delivery note and counted quantity side by side."""

    receipt_no = forms.CharField(label="Receipt number", max_length=50)
    receipt_quantity = forms.IntegerField(label="Quantity on delivery note", min_value=1)
    quantity = forms.IntegerField(label="Counted quantity", min_value=1)
    note = forms.CharField(label="Note (required if the quantities differ)", required=False,
                           widget=forms.Textarea(attrs={"rows": 2}))


class IssueForm(forms.Form):
    """Issue form (FR-13)."""

    issue_type = forms.ChoiceField(label="Issue type", choices=StockMovement.ISSUE_TYPE_CHOICES)
    quantity = forms.IntegerField(label="Quantity", min_value=1)
    note = forms.CharField(label="Note", required=False, widget=forms.Textarea(attrs={"rows": 2}))


class TransferForm(forms.Form):
    """Transfer form (FR-14)."""

    to_location = forms.ModelChoiceField(label="New location", queryset=Location.objects.all())
    note = forms.CharField(label="Note", required=False, widget=forms.Textarea(attrs={"rows": 2}))
    