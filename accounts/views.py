from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .decorators import role_required
from .models import AuditLog
from .roles import MANAGER


@login_required
def home(request):
    return render(request, 'home.html')


@role_required(MANAGER)
def audit_log_list(request):
    logs = AuditLog.objects.select_related('user', 'product')[:200]
    return render(request, 'accounts/audit_log_list.html', {'logs': logs})
