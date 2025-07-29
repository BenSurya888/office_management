from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required  # ✅ ini yang benar
from django.views.decorators.http import require_POST
from .models import Attendance
from django.utils import timezone
from datetime import time
from django.contrib.auth import authenticate, login

@login_required
def dashboard(request):
    now = timezone.localtime()
    current_time = now.time()

    # Dummy logic sementara (karena database belum siap)
    show_check_in = True
    show_check_out = True
    record = None

    return render(request, 'attendance/dashboard.html', {
        'record': record,
        'now': now,
        'show_check_in': show_check_in,
        'show_check_out': show_check_out,
    })

@require_POST
@login_required
def check_in(request):
    try:
        now = timezone.localtime()
        record, _ = Attendance.objects.get_or_create(user=request.user, date=now.date())
        if not record.check_in:
            record.check_in = now.time()
            record.save()
    except:
        pass  # sementara diamkan jika Attendance belum ada
    return redirect('dashboard')

@require_POST
@login_required
def check_out(request):
    try:
        now = timezone.localtime()
        record = Attendance.objects.filter(user=request.user, date=now.date()).first()
        if record and not record.check_out:
            record.check_out = now.time()
            record.save()
    except:
        pass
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
            return redirect('dashboard')
        else:
            return render(request, 'attendance/login.html', {'error': 'Username atau password salah.'})
    return render(request, 'attendance/login.html')
