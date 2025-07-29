from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .models import Attendance
from django.utils import timezone
from datetime import time
from django.contrib.auth import authenticate, login

def dashboard(request):
    now = timezone.localtime()
    current_time = now.time()

    # Button visibility logic
    show_check_in = time(7, 30) <= current_time <= time(8, 30)
    show_check_out = time(16, 45) <= current_time <= time(18, 0)

    today = now.date()
    record = Attendance.objects.filter(user=request.user, date=today).first()

    return render(request, 'attendance/dashboard.html', {
        'record': record,
        'now': now,
        'show_check_in': show_check_in,
        'show_check_out': show_check_out,
    })

@require_POST
def check_in(request):
    now = timezone.localtime()
    record, _ = Attendance.objects.get_or_create(user=request.user, date=now.date())
    if not record.check_in:
        record.check_in = now.time()
        record.save()
    return redirect('dashboard')

@require_POST
def check_out(request):
    now = timezone.localtime()
    record = Attendance.objects.filter(user=request.user, date=now.date()).first()
    if record and not record.check_out:
        record.check_out = now.time()
        record.save()
    return redirect('dashboard')

def login_view(request):
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user is not None:
            login(request, user)
            return redirect('success_page')  
        else:
            return render(request, 'login.html', {'error': 'Username atau password salah.'})
    return render(request, 'login.html')
