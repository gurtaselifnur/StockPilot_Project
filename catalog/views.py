from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render

from accounts.decorators import role_required
from accounts.roles import PURCHASING, WAREHOUSE

from .forms import LocationForm, ProductForm, SupplierForm
from .models import Product
from .repositories import LocationRepository, ProductRepository, SupplierRepository

product_repo = ProductRepository()
location_repo = LocationRepository()
supplier_repo = SupplierRepository()


@role_required(WAREHOUSE, PURCHASING)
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


@role_required(WAREHOUSE, PURCHASING)
def product_lookup(request):
    """Barkod okuyucu veya elle yazılan stok koduyla ürünü açar (FR-08)."""
    code = request.GET.get("code", "").strip()
    product = product_repo.get_by_stock_code(code)
    if product:
        return redirect("catalog:product_detail", pk=product.pk)
    messages.error(request, f"'{code}' stok kodlu ürün bulunamadı.")
    return redirect("catalog:product_list")


@role_required(WAREHOUSE, PURCHASING)
def product_detail(request, pk):
    product = product_repo.get_by_id(pk)
    if product is None:
        raise Http404("Ürün bulunamadı.")
    return render(request, "catalog/product_detail.html", {"product": product})


@role_required(PURCHASING)
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        product = product_repo.save(form.save(commit=False))
        messages.success(request, f"{product.stock_code} eklendi.")
        return redirect("catalog:product_detail", pk=product.pk)
    return render(request, "catalog/product_form.html", {"form": form, "title": "Yeni ürün"})


@role_required(PURCHASING)
def product_update(request, pk):
    product = product_repo.get_by_id(pk)
    if product is None:
        raise Http404("Ürün bulunamadı.")
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        product_repo.save(form.save(commit=False))
        messages.success(request, f"{product.stock_code} güncellendi.")
        return redirect("catalog:product_detail", pk=product.pk)
    return render(request, "catalog/product_form.html", {
        "form": form, "title": f"{product.stock_code} düzenle"
    })


@role_required(WAREHOUSE)
def location_list(request):
    form = LocationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        location = location_repo.save(form.save(commit=False))
        messages.success(request, f"{location} eklendi.")
        return redirect("catalog:location_list")
    return render(request, "catalog/location_list.html", {
        "form": form,
        "locations": location_repo.list_with_product_counts(),
    })


@role_required(PURCHASING)
def supplier_list(request):
    return render(request, "catalog/supplier_list.html", {
        "suppliers": supplier_repo.list_with_product_counts(),
    })


@role_required(PURCHASING)
def supplier_create(request):
    form = SupplierForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        supplier = supplier_repo.save(form.save(commit=False))
        messages.success(request, f"{supplier.name} eklendi.")
        return redirect("catalog:supplier_list")
    return render(request, "catalog/form.html", {
        "form": form, "title": "Yeni tedarikçi", "back_url": "catalog:supplier_list",
    })


@role_required(PURCHASING)
def supplier_update(request, pk):
    supplier = supplier_repo.get_by_id(pk)
    if supplier is None:
        raise Http404("Tedarikçi bulunamadı.")
    form = SupplierForm(request.POST or None, instance=supplier)
    if request.method == "POST" and form.is_valid():
        supplier_repo.save(form.save(commit=False))
        messages.success(request, f"{supplier.name} güncellendi.")
        return redirect("catalog:supplier_list")
    return render(request, "catalog/form.html", {
        "form": form, "title": f"{supplier.name} düzenle", "back_url": "catalog:supplier_list",
    })