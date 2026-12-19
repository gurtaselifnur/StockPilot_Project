from django.contrib import admin
from django.urls import include, path

from accounts.views import home

urlpatterns = [
    path('', home, name='home'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('catalog.urls')),
    path('', include('inventory.urls')),
    path('replenishment/', include('replenishment.urls')),
    path('reservations/', include('reservations.urls')),
    path('counts/', include('counts.urls')),
]


