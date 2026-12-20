from django.urls import path

from . import views

app_name = "counts"

urlpatterns = [
    path("", views.count_list, name="count_list"),
    path("<int:pk>/", views.count_detail, name="count_detail"),
    path("lines/<int:pk>/count/", views.line_enter_count, name="line_enter_count"),
    path("lines/<int:pk>/recount/", views.line_recount, name="line_recount"),
    path("lines/<int:pk>/propose/", views.line_propose, name="line_propose"),
    path("pending/", views.pending_list, name="pending_list"),
    path("lines/<int:pk>/approve/", views.line_approve, name="line_approve"),
    path("lines/<int:pk>/reject/", views.line_reject, name="line_reject"),
    path("history/", views.adjustment_history, name="adjustment_history"),
]
