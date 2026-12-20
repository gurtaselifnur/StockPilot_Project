from django import forms

from catalog.models import Location, Product

from .models import CountLine


class StartCountForm(forms.Form):
    """Start a count for selected products or for all products in a location (FR-22)."""

    products = forms.ModelMultipleChoiceField(
        label="Products", queryset=Product.objects.all(), required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    location = forms.ModelChoiceField(
        label="Or count a whole location", queryset=Location.objects.all(), required=False,
    )

    def selected_products(self):
        """Products chosen one by one, or all products of the chosen location."""
        location = self.cleaned_data.get("location")
        if location:
            return list(location.products.all())
        return list(self.cleaned_data.get("products") or [])


class ProposeForm(forms.Form):
    """Reason and explanation for an adjustment proposal (FR-24)."""

    reason = forms.ChoiceField(label="Reason", choices=[("", "Select a reason")] + CountLine.REASON_CHOICES,
                               required=False)
    explanation = forms.CharField(label="Explanation", required=False)
