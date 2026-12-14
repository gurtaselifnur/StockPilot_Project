from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render

from .models import Product
from .repositories import ProductRepository

product_repo = ProductRepository()


def product_list(request):
    q = request.GET.get("q", "")
    category = request.GET.get("category", "")
    color = request.GET.get("color", "")
    page_obj = product_repo.search(
        query=q,
        category=category or None,
        color=color or None,
        page=request.GET.get("page", 1),
    )
    return render(request, "catalog/product_list.html", {
        "page_obj": page_obj,
        "q": q,
        "category": category,
        "color": color,
        "categories": Product.Category.choices,
        "colors": product_repo.list_colors(),
    })


def product_lookup(request):
    """Barkod okuyucu veya elle yazılan stok koduyla ürünü açar (FR-08)."""
    code = request.GET.get("code", "").strip()
    product = product_repo.get_by_stock_code(code)
    if product:
        return redirect("catalog:product_detail", pk=product.pk)
    messages.error(request, f"'{code}' stok kodlu ürün bulunamadı.")
    return redirect("catalog:product_list")


def product_detail(request, pk):
    product = product_repo.get_by_id(pk)
    if product is None:
        raise Http404("Ürün bulunamadı.")
    return render(request, "catalog/product_detail.html", {"product": product})