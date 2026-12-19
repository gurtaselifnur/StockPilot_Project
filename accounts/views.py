from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from replenishment.dashboard import DashboardService

from .decorators import role_required
from .models import AuditLog
from .roles import MANAGER


@login_required
def home(request):
    """Home page with a summary for the user's roles (FR-32)."""
    dashboard = DashboardService()
    return render(request, 'home.html', {
        'critical_stocks': dashboard.critical_stocks(),
        'open_suggestion_count': dashboard.open_suggestion_count(),
        'open_purchase_requests': dashboard.open_purchase_requests(),
        'open_reservations': dashboard.open_reservations(),
        'pending_adjustments': dashboard.pending_adjustments(),
    })


@role_required(MANAGER)
def audit_log_list(request):
    logs = AuditLog.objects.select_related('user', 'product')[:200]
    return render(request, 'accounts/audit_log_list.html', {'logs': logs})
