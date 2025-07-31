from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.apps import apps
from .models import LoginAttempt
from datetime import time
from django.contrib.auth import logout
from django.shortcuts import redirect

# Fungsi untuk mengecek apakah user adalah HR
def is_hr(user):
    return user.groups.filter(name='HR').exists()

# Dashboard untuk HR
@login_required
@user_passes_test(is_hr)
def hr_dashboard(request):
    Attendance = apps.get_model('attendance', 'Attendance')
    records = Attendance.objects.select_related('user').order_by('-timestamp')[:50]
    return render(request, 'attendance/hr_dashboard.html', {'records': records})

# Dashboard untuk Karyawan
@login_required
def dashboard(request):
    Attendance = apps.get_model('attendance', 'Attendance')  

    now = timezone.localtime()
    current_time = now.time()
    today = now.date()

    check_in_record = Attendance.objects.filter(
        user=request.user,
        check_type='IN',
        timestamp__date=today
    ).first()

    check_out_record = Attendance.objects.filter(
        user=request.user,
        check_type='OUT',
        timestamp__date=today
    ).first()

    show_check_in = (
        time(10, 0) <= current_time <= time(11, 30)
        and check_in_record is None
    )

    show_check_out = (
        time(10, 10) <= current_time <= time(11, 50)
        and check_in_record is not None
        and check_out_record is None
    )

    if check_in_record and not check_out_record and current_time > time(12, 10):
        Attendance.objects.create(user=request.user, check_type='OUT')
        messages.info(request, "Check Out otomatis dilakukan karena lewat 30 menit.")

    history = Attendance.objects.filter(user=request.user).order_by('-timestamp')[:7]

    return render(request, 'attendance/dashboard.html', {
        'now': now,
        'check_in_record': check_in_record,
        'check_out_record': check_out_record,
        'show_check_in': show_check_in,
        'show_check_out': show_check_out,
        'history': history,
    })

# Fungsi Check In
@require_POST
@login_required
def check_in(request):
    Attendance = apps.get_model('attendance', 'Attendance')  
    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    if not (time(10, 0) <= current_time <= time(11, 30)):
        messages.error(request, "Check In hanya diperbolehkan antara 07:00 - 07:30.")
        return redirect('dashboard')

    existing_checkin = Attendance.objects.filter(
        user=request.user,
        check_type='IN',
        timestamp__date=today
    ).first()

    if existing_checkin:
        messages.warning(request, "Kamu sudah melakukan Check In hari ini.")
    else:
        Attendance.objects.create(user=request.user, check_type='IN')
        messages.success(request, "Check In berhasil!")

    return redirect('dashboard')

# Fungsi Check Out
@require_POST
@login_required
def check_out(request):
    Attendance = apps.get_model('attendance', 'Attendance')

    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    if not (time(10, 10) <= current_time <= time(11, 50)):
        messages.error(request, "Check Out hanya diperbolehkan antara 17:00 - 17:30.")
        return redirect('dashboard')

    check_in_record = Attendance.objects.filter(
        user=request.user,
        check_type='IN',
        timestamp__date=today
    ).first()

    check_out_record = Attendance.objects.filter(
        user=request.user,
        check_type='OUT',
        timestamp__date=today
    ).first()

    if not check_in_record:
        messages.error(request, "Kamu belum Check In hari ini.")
    elif check_out_record:
        messages.warning(request, "Kamu sudah Check Out hari ini.")
    else:
        Attendance.objects.create(user=request.user, check_type='OUT')
        messages.success(request, "Check Out berhasil!")

    return redirect('dashboard')

# Login View dengan redirect berdasarkan role
def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            LoginAttempt.objects.create(user=user, success=True)

            # Redirect berdasarkan role
            if user.groups.filter(name='HR').exists():
                return redirect('hr_dashboard')
            else:
                return redirect('dashboard')

        else:
            try:
                user_obj = User.objects.get(username=username)
                LoginAttempt.objects.create(user=user_obj, success=False, error_message="Password salah")
            except User.DoesNotExist:
                pass
            return render(request, 'attendance/login.html', {'error': 'Username atau password salah.'})

    return render(request, 'attendance/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, "Kamu telah berhasil Logout.")
    return render(request, 'attendance/login.html')

