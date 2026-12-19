from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    path("", views.reservation_list, name="reservation_list"),
    path("new/", views.reservation_create, name="reservation_create"),
    path("<int:pk>/deliver/", views.reservation_deliver, name="reservation_deliver"),
    path("<int:pk>/cancel/", views.reservation_cancel, name="reservation_cancel"),
]
