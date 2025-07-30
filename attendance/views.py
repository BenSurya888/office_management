from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .models import Attendance, LoginAttempt
from django.utils import timezone
from datetime import time
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User

@login_required
def dashboard(request):
    now = timezone.localtime()
    current_time = now.time()
    today = now.date()

    record, _ = Attendance.objects.get_or_create(user=request.user, date=today)

    show_check_in = (
        time(7, 0) <= current_time <= time(7, 30)
        and record.check_in is None
    )

    show_check_out = (
        time(17, 0) <= current_time <= time(17, 30)
        and record.check_in is not None
        and record.check_out is None
    )

    if record.check_in and record.check_out is None and current_time > time(18, 0):
        record.check_out = current_time
        record.save()
        messages.info(request, "Check Out otomatis dilakukan karena lewat 30 menit.")

    history = Attendance.objects.filter(user=request.user).order_by('-date')[:7]

    return render(request, 'attendance/dashboard.html', {
        'now': now,
        'record': record,
        'show_check_in': show_check_in,
        'show_check_out': show_check_out,
        'history': history,
    })

@require_POST
@login_required
def check_in(request):
    now = timezone.localtime()
    date_today = now.date()
    current_time = now.time()

    if not (time(7, 0) <= current_time <= time(7, 30)):
        messages.error(request, "Check In hanya diperbolehkan antara 07:00 - 07:30.")
        return redirect('dashboard')

    record, created = Attendance.objects.get_or_create(user=request.user, date=date_today)

    if record.check_in:
        messages.warning(request, "Kamu sudah melakukan Check In hari ini.")
    else:
        record.check_in = current_time
        record.save()
        messages.success(request, "Check In berhasil!")

    return redirect('dashboard')

@require_POST
@login_required
def check_out(request):
    now = timezone.localtime()
    date_today = now.date()
    current_time = now.time()

    if not (time(17, 0) <= current_time <= time(17, 30)):
        messages.error(request, "Check Out hanya diperbolehkan antara 17:00 - 17:30.")
        return redirect('dashboard')

    record = Attendance.objects.filter(user=request.user, date=date_today).first()

    if not record or not record.check_in:
        messages.error(request, "Kamu belum Check In hari ini.")
    elif record.check_out:
        messages.warning(request, "Kamu sudah Check Out hari ini.")
    else:
        record.check_out = current_time
        record.save()
        messages.success(request, "Check Out berhasil!")

    return redirect('dashboard')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            LoginAttempt.objects.create(user=user, success=True)
            return redirect('dashboard')
        else:
            try:
                user_obj = User.objects.get(username=username)
                LoginAttempt.objects.create(user=user_obj, success=False, error_message="Password salah")
            except User.DoesNotExist:
                pass
            return render(request, 'attendance/login.html', {'error': 'Username atau password salah.'})
    return render(request, 'attendance/login.html')
