from django import forms

from .models import Location, Product, Supplier
from .repositories import ProductRepository


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "stock_code", "model_name", "color", "category", "unit",
            "min_stock_level", "default_supplier", "location",
        ]

    def clean_stock_code(self):
        code = self.cleaned_data["stock_code"].strip().upper()
        if ProductRepository().stock_code_exists(code, exclude_id=self.instance.pk):
            raise forms.ValidationError("This stock code is already used by another product.")
        return code

class LocationForm(forms.ModelForm):
    class Meta:
        model = Location
        fields = ["cabinet", "drawer"]


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["name", "contact_info", "lead_time_days"]