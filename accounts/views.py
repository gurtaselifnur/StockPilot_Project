from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .decorators import role_required
from .roles import MANAGER


@login_required
def home(request):
    return render(request, 'home.html')


@role_required(MANAGER)
def audit_log_list(request):
    return render(request, 'accounts/audit_log_list.html')
