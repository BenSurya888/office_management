from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.apps import apps
from django.utils import timezone
from datetime import time
from collections import defaultdict
from .models import LoginAttempt


# Cek apakah user adalah HR
def is_hr(user):
    return user.is_staff

# ========== DASHBOARD HR ==========

@login_required
@user_passes_test(is_hr)
def hr_dashboard(request):
    users = User.objects.filter(is_superuser=False)
    return render(request, 'attendance/hr_dashboard.html', {'users': users})

@login_required
@user_passes_test(is_hr)
def user_attendance(request, user_id):
    Attendance = apps.get_model('attendance', 'Attendance')
    user = get_object_or_404(User, pk=user_id)

    now = timezone.localtime()
    day_range = int(request.GET.get('range', '30'))  # default 30 hari
    start_date = now.date() - timezone.timedelta(days=day_range)

    records = Attendance.objects.filter(
        user=user,
        timestamp__date__range=(start_date, now.date()),
        success=True
    )

    attendance_by_date = defaultdict(lambda: {'IN': None, 'OUT': None})

    for record in records:
        local_ts = timezone.localtime(record.timestamp)
        date = local_ts.date()
        time_obj = local_ts.time()

        if record.check_type == 'IN':
            if not attendance_by_date[date]['IN'] or time_obj < attendance_by_date[date]['IN']:
                attendance_by_date[date]['IN'] = time_obj
        elif record.check_type == 'OUT':
            if not attendance_by_date[date]['OUT'] or time_obj > attendance_by_date[date]['OUT']:
                attendance_by_date[date]['OUT'] = time_obj

    formatted_attendance = []
    for date, times in sorted(attendance_by_date.items(), reverse=True):
        formatted_attendance.append((
            date,
            {
                'IN': times['IN'].strftime('%H:%M') if times['IN'] else None,
                'OUT': times['OUT'].strftime('%H:%M') if times['OUT'] else None,
            }
        ))

    return render(request, 'attendance/user_attendance.html', {
        'user': user,
        'attendance_data': formatted_attendance,
        'selected_range': day_range,
    })

# ========== DASHBOARD USER ==========

@login_required
def dashboard(request):
    Attendance = apps.get_model('attendance', 'Attendance')

    now = timezone.localtime()
    current_time = now.time()
    today = now.date()

    check_in_start, check_in_end = settings.CHECK_IN_TIME_RANGE
    check_out_start, check_out_end = settings.CHECK_OUT_TIME_RANGE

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
        check_in_start <= current_time <= check_in_end
        and check_in_record is None
    )

    show_check_out = (
        check_out_start <= current_time <= check_out_end
        and check_in_record is not None
        and check_out_record is None
    )

    if check_in_record and not check_out_record and current_time > time(18, 0):
        Attendance.objects.create(user=request.user, check_type='OUT')
        messages.info(request, "Check Out otomatis dilakukan karena lewat dari jam 18:00.")

    history = Attendance.objects.filter(user=request.user).order_by('-timestamp')[:7]

    return render(request, 'attendance/dashboard.html', {
        'now': now,
        'check_in_record': check_in_record,
        'check_out_record': check_out_record,
        'show_check_in': show_check_in,
        'show_check_out': show_check_out,
        'history': history,
    })

# ========== ABSENSI ACTION ==========

@require_POST
@login_required
def check_in(request):
    Attendance = apps.get_model('attendance', 'Attendance')
    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    check_in_start, check_in_end = settings.CHECK_IN_TIME_RANGE
    if not (check_in_start <= current_time <= check_in_end):
        messages.error(request, "Check In hanya diperbolehkan antara 08:00 - 09:00.")
        return redirect('dashboard')

    existing = Attendance.objects.filter(
        user=request.user, check_type='IN', timestamp__date=today
    ).first()

    if existing:
        messages.warning(request, "Kamu sudah Check In hari ini.")
    else:
        Attendance.objects.create(user=request.user, check_type='IN', success=True)
        messages.success(request, "Check In berhasil!")

    return redirect('dashboard')

@require_POST
@login_required
def check_out(request):
    Attendance = apps.get_model('attendance', 'Attendance')
    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    check_out_start, check_out_end = settings.CHECK_OUT_TIME_RANGE
    if not (check_out_start <= current_time <= check_out_end):
        messages.error(request, "Check Out hanya diperbolehkan antara 17:00 - 18:00.")
        return redirect('dashboard')

    check_in_record = Attendance.objects.filter(
        user=request.user, check_type='IN', timestamp__date=today
    ).first()
    check_out_record = Attendance.objects.filter(
        user=request.user, check_type='OUT', timestamp__date=today
    ).first()

    if not check_in_record:
        messages.error(request, "Kamu belum Check In.")
    elif check_out_record:
        messages.warning(request, "Kamu sudah Check Out hari ini.")
    else:
        Attendance.objects.create(user=request.user, check_type='OUT', success=True)
        messages.success(request, "Check Out berhasil!")

    return redirect('dashboard')

# ========== AUTH ==========

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user:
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

def logout_view(request):
    logout(request)
    return render(request, 'attendance/login.html')

# ========== KELOLA USER HR ==========

@login_required
@user_passes_test(is_hr)
def manage_users(request):
    users = User.objects.all()
    return render(request, 'attendance/manage_users.html', {'users': users})

@login_required
@user_passes_test(is_hr)
def create_user(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('manage_users')
    else:
        form = UserCreationForm()
    return render(request, 'attendance/user_form.html', {'form': form, 'action': 'Tambah'})

@login_required
@user_passes_test(is_hr)
def edit_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        form = UserChangeForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect('manage_users')
    else:
        form = UserChangeForm(instance=user)
    return render(request, 'attendance/user_form.html', {'form': form, 'action': 'Edit'})

@login_required
@user_passes_test(is_hr)
def delete_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        user.delete()
        return redirect('manage_users')
    return render(request, 'attendance/confirm_delete.html', {'user': user})
