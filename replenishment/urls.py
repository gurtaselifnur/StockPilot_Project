from django.urls import path

from . import views

app_name = "replenishment"

urlpatterns = [
    path("suggestions/", views.suggestion_list, name="suggestion_list"),
    path("suggestions/create-request/", views.create_request, name="create_request"),
    path("requests/", views.request_list, name="request_list"),
    path("requests/<int:pk>/", views.request_detail, name="request_detail"),
    path("requests/<int:pk>/status/", views.change_status, name="change_status"),
]
