from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("products/<int:pk>/receive/", views.movement_create, {"movement_type": "receipt"}, name="receive"),
    path("products/<int:pk>/issue/", views.movement_create, {"movement_type": "issue"}, name="issue"),
    path("products/<int:pk>/transfer/", views.movement_create, {"movement_type": "transfer"}, name="transfer"),
]
