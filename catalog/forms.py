from django import forms

from .models import Product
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
            raise forms.ValidationError("Bu stok kodu başka bir üründe kullanılıyor.")
        return code