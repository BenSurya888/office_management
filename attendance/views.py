import requests
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.apps import apps
from django.views.decorators.http import require_POST
from datetime import time, datetime
from django.shortcuts import redirect
from .models import HariLibur
from django.utils import timezone
from datetime import time, timedelta
from collections import defaultdict
from .models import LoginAttempt
import openpyxl
from openpyxl.styles import Font
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile
def is_hr(user):
    return user.is_staff

@login_required
@user_passes_test(is_hr)
def export_attendance_all(request):
    Attendance = apps.get_model("attendance", "Attendance")
    LeaveRequest = apps.get_model("attendance", "LeaveRequest")
    User = apps.get_model("auth", "User")

    # Ambil tanggal dari GET
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")
    today = timezone.localdate()

    if start_date_str and end_date_str:
        start_date = parse_date(start_date_str)
        end_date = parse_date(end_date_str)
    else:
        start_date = today.replace(day=1)
        end_date = today

    users = User.objects.filter(is_superuser=False, is_staff=False)
    wb = openpyxl.Workbook()

    # === Sheet 1: Detail Absensi ===
    ws1 = wb.active
    ws1.title = "Detail Absensi"
    ws1.append(["Nama", "Username", "Tanggal", "Check In", "Check Out", "Status"])
    for cell in ws1[1]:
        cell.font = Font(bold=True)

    for user in users:
        dates = Attendance.objects.filter(
            user=user, success=True,
            timestamp__date__range=(start_date, end_date)
        ).order_by("timestamp")

        by_date = {}
        for record in dates:
            local_dt = timezone.localtime(record.timestamp)
            date = local_dt.date()
            if date not in by_date:
                by_date[date] = {"IN": None, "OUT": None}
            if record.check_type == "IN":
                if not by_date[date]["IN"] or local_dt.time() < by_date[date]["IN"]:
                    by_date[date]["IN"] = local_dt.time()
            elif record.check_type == "OUT":
                if not by_date[date]["OUT"] or local_dt.time() > by_date[date]["OUT"]:
                    by_date[date]["OUT"] = local_dt.time()

        for date, times in by_date.items():
            status = "Hadir" if times["IN"] or times["OUT"] else "Alpha"
            ws1.append([
                user.first_name,
                user.username,
                date.strftime("%Y-%m-%d"),
                times["IN"].strftime("%H:%M") if times["IN"] else "-",
                times["OUT"].strftime("%H:%M") if times["OUT"] else "-",
                status
            ])

    # === Sheet 2: Rekap ===
    ws2 = wb.create_sheet(title="Rekap")
    ws2.append(["Nama", "Total Hari Kerja", "Hadir", "Alpha", "Cuti", "Lembur"])
    for cell in ws2[1]:
        cell.font = Font(bold=True)

    total_days = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
        if (start_date + timedelta(days=i)).weekday() < 5
    ]

    for user in users:
        hadir_count = Attendance.objects.filter(
            user=user, check_type="IN", success=True,
            timestamp__date__range=(start_date, end_date)
        ).count()
        alpha_count = len(total_days) - hadir_count

        cuti_count = LeaveRequest.objects.filter(
            user=user, leave_type="cuti", status="approved",
            start_date__lte=end_date, end_date__gte=start_date
        ).count()
        lembur_count = LeaveRequest.objects.filter(
            user=user, leave_type="lembur", status="approved",
            start_date__lte=end_date, end_date__gte=start_date
        ).count()

        ws2.append([
            user.first_name,
            len(total_days),
            hadir_count,
            alpha_count,
            cuti_count,
            lembur_count
        ])

    # === Sheet 3: Riwayat Cuti & Lembur ===
    ws3 = wb.create_sheet(title="Cuti & Lembur")
    ws3.append(["Nama", "Jenis", "Tanggal", "Jam", "Alasan", "Status"])
    for cell in ws3[1]:
        cell.font = Font(bold=True)

    for req in LeaveRequest.objects.filter(
        start_date__lte=end_date, end_date__gte=start_date
    ).order_by("start_date"):
        jam = "-"
        if req.leave_type == "lembur":
            jam = f"{req.start_time} - {req.end_time}"
        ws3.append([
            req.user.first_name,
            req.get_leave_type_display(),
            f"{req.start_date} - {req.end_date}",
            jam,
            req.reason,
            req.get_status_display()
        ])

    # Output file
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="rekap_absensi.xlsx"'
    wb.save(response)
    return response

@login_required
@user_passes_test(is_hr)
def export_attendance_user(request, user_id):
    Attendance = apps.get_model("attendance", "Attendance")
    LeaveRequest = apps.get_model("attendance", "LeaveRequest")
    User = apps.get_model("auth", "User")

    # Ambil tanggal dari GET
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")
    today = timezone.localdate()

    if start_date_str and end_date_str:
        start_date = parse_date(start_date_str)
        end_date = parse_date(end_date_str)
    else:
        start_date = today.replace(day=1)
        end_date = today

    user = get_object_or_404(User, pk=user_id, is_superuser=False, is_staff=False)
    wb = openpyxl.Workbook()

    # === Sheet 1: Detail Absensi ===
    ws1 = wb.active
    ws1.title = "Detail Absensi"
    ws1.append(["Tanggal", "Check In", "Check Out", "Status"])
    for cell in ws1[1]:
        cell.font = Font(bold=True)

    records = Attendance.objects.filter(
        user=user, success=True,
        timestamp__date__range=(start_date, end_date)
    ).order_by("timestamp")

    by_date = {}
    for record in records:
        local_dt = timezone.localtime(record.timestamp)
        date = local_dt.date()
        if date not in by_date:
            by_date[date] = {"IN": None, "OUT": None}
        if record.check_type == "IN":
            if not by_date[date]["IN"] or local_dt.time() < by_date[date]["IN"]:
                by_date[date]["IN"] = local_dt.time()
        elif record.check_type == "OUT":
            if not by_date[date]["OUT"] or local_dt.time() > by_date[date]["OUT"]:
                by_date[date]["OUT"] = local_dt.time()

    for date, times in by_date.items():
        status = "Hadir" if times["IN"] or times["OUT"] else "Alpha"
        ws1.append([
            date.strftime("%Y-%m-%d"),
            times["IN"].strftime("%H:%M") if times["IN"] else "-",
            times["OUT"].strftime("%H:%M") if times["OUT"] else "-",
            status
        ])

    # === Sheet 2: Rekap ===
    ws2 = wb.create_sheet(title="Rekap")
    ws2.append(["Total Hari Kerja", "Hadir", "Alpha", "Cuti", "Lembur"])
    for cell in ws2[1]:
        cell.font = Font(bold=True)

    total_days = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
        if (start_date + timedelta(days=i)).weekday() < 5
    ]
    hadir_count = Attendance.objects.filter(
        user=user, check_type="IN", success=True,
        timestamp__date__range=(start_date, end_date)
    ).count()
    alpha_count = len(total_days) - hadir_count
    cuti_count = LeaveRequest.objects.filter(
        user=user, leave_type="cuti", status="approved",
        start_date__lte=end_date, end_date__gte=start_date
    ).count()
    lembur_count = LeaveRequest.objects.filter(
        user=user, leave_type="lembur", status="approved",
        start_date__lte=end_date, end_date__gte=start_date
    ).count()
    ws2.append([len(total_days), hadir_count, alpha_count, cuti_count, lembur_count])

    # === Sheet 3: Riwayat Cuti & Lembur ===
    ws3 = wb.create_sheet(title="Cuti & Lembur")
    ws3.append(["Jenis", "Tanggal", "Jam", "Alasan", "Status"])
    for cell in ws3[1]:
        cell.font = Font(bold=True)

    for req in LeaveRequest.objects.filter(
        user=user,
        start_date__lte=end_date, end_date__gte=start_date
    ).order_by("start_date"):
        jam = "-"
        if req.leave_type == "lembur":
            jam = f"{req.start_time} - {req.end_time}"
        ws3.append([
            req.get_leave_type_display(),
            f"{req.start_date} - {req.end_date}",
            jam,
            req.reason,
            req.get_status_display()
        ])

    # Output
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"rekap_absensi_{user.username}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

@login_required
@user_passes_test(is_hr)
def import_attendance_excel(request):
    if request.method == "POST" and request.FILES.get("file"):
        Attendance = apps.get_model("attendance", "Attendance")
        User = apps.get_model("auth", "User")
        file = request.FILES["file"]
        wb = openpyxl.load_workbook(file)
        ws = wb.active

        imported = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            username, date_str, check_in, check_out = row[:4]
            user = User.objects.filter(username=username).first()
            if not user:
                continue
            date = parse_date(str(date_str))
            if check_in and check_in != "-":
                Attendance.objects.get_or_create(
                    user=user,
                    check_type="IN",
                    timestamp=timezone.make_aware(datetime.combine(date, datetime.strptime(check_in, "%H:%M").time())),
                    defaults={"success": True}
                )
            if check_out and check_out != "-":
                Attendance.objects.get_or_create(
                    user=user,
                    check_type="OUT",
                    timestamp=timezone.make_aware(datetime.combine(date, datetime.strptime(check_out, "%H:%M").time())),
                    defaults={"success": True}
                )
            imported += 1

        messages.success(request, f"Berhasil import {imported} data absensi.")
    return redirect("hr_dashboard")

@login_required
@user_passes_test(lambda u: u.is_staff)
def fetch_libur_api(request):
    url = "https://api-harilibur.vercel.app/api"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        inserted = 0
        for item in data:
            if item.get("is_national_holiday", False):
                tanggal = datetime.strptime(item["holiday_date"], "%Y-%m-%d").date()
                keterangan = item["holiday_name"]

                _, created = HariLibur.objects.get_or_create(
                    tanggal=tanggal, defaults={"keterangan": keterangan}
                )
                if created:
                    inserted += 1

        messages.success(request, f"{inserted} hari libur berhasil diimpor dari API.")
    except Exception as e:
        messages.error(request, f"Gagal mengambil data libur: {e}")

    return redirect("hr_dashboard")

@login_required
@user_passes_test(lambda u: u.is_staff)
def fetch_libur_api(request):
    url = "https://api-harilibur.vercel.app/api"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        inserted = 0
        for item in data:
            if item.get("is_national_holiday", False):
                tanggal = datetime.strptime(item["holiday_date"], "%Y-%m-%d").date()
                keterangan = item["holiday_name"]

                _, created = HariLibur.objects.get_or_create(
                    tanggal=tanggal, defaults={"keterangan": keterangan}
                )
                if created:
                    inserted += 1

        messages.success(request, f" hari libur berhasil diimpor dari API.")
    except Exception as e:
        messages.error(request, f"Gagal mengambil data libur: {e}")

    return redirect("hr_dashboard")

@login_required
@user_passes_test(is_hr)
def report_absen(request):
    Attendance = apps.get_model("attendance", "Attendance")
    User = apps.get_model("auth", "User")
    users = User.objects.filter(is_superuser=False, is_staff=False)

    today = timezone.localdate()
    start_date = today - timedelta(days=90)

    all_dates = [
        start_date + timedelta(days=i)
        for i in range((today - start_date).days + 1)
        if (start_date + timedelta(days=i)).weekday() < 5
    ]

    grouped_by_month = defaultdict(list)
    month_labels = {}

    for date in all_dates:
        key = date.strftime("%Y-%m")
        label = date.strftime("%B %Y")
        grouped_by_month[key].append(date)
        month_labels[key] = label

    selected_month = request.GET.get("month")
    selected_dates = []
    alpha_data = []
    if selected_month and selected_month in grouped_by_month:
        selected_dates = grouped_by_month[selected_month]
        for date in sorted(selected_dates, reverse=True):
            alpha_users = []
            for user in users:
                has_in = Attendance.objects.filter(
                    user=user, timestamp__date=date, check_type="IN", success=True
                ).exists()
                has_out = Attendance.objects.filter(
                    user=user, timestamp__date=date, check_type="OUT", success=True
                ).exists()
                if not has_in and not has_out:
                    alpha_users.append(user)
            if alpha_users:
                alpha_data.append((date, alpha_users))

    return render(
        request,
        "attendance/report_absen.html",
        {
            "month_labels": month_labels,
            "selected_month": selected_month,
            "alpha_data": alpha_data,
        },
    )

@login_required
@user_passes_test(is_hr)
def hr_dashboard(request):
    pending_requests = LeaveRequest.objects.filter(status="pending").count()
    users = User.objects.filter(is_superuser=False, is_staff=False)
    HariLibur = apps.get_model("attendance", "HariLibur")
    today = timezone.localdate()
    daftar_libur = HariLibur.objects.filter(tanggal__gt=today).order_by("tanggal")

    return render(
        request,
        "attendance/hr_dashboard.html",
        {
            "users": users,
            "daftar_libur": daftar_libur,
            "pending_requests": pending_requests,
        },
    )

@login_required
@user_passes_test(is_hr)
def user_attendance(request, user_id):
    Attendance = apps.get_model("attendance", "Attendance")
    user = get_object_or_404(User, pk=user_id)

    now = timezone.localtime()
    day_range = int(request.GET.get("range", "30"))  # default 30 hari
    start_date = now.date() - timezone.timedelta(days=day_range)

    records = Attendance.objects.filter(
        user=user, timestamp__date__range=(start_date, now.date()), success=True
    )

    attendance_by_date = defaultdict(lambda: {"IN": None, "OUT": None})

    for record in records:
        local_ts = timezone.localtime(record.timestamp)
        date = local_ts.date()
        time_obj = local_ts.time()

        if record.check_type == "IN":
            if (
                not attendance_by_date[date]["IN"]
                or time_obj < attendance_by_date[date]["IN"]
            ):
                attendance_by_date[date]["IN"] = time_obj
        elif record.check_type == "OUT":
            if (
                not attendance_by_date[date]["OUT"]
                or time_obj > attendance_by_date[date]["OUT"]
            ):
                attendance_by_date[date]["OUT"] = time_obj

    formatted_attendance = []
    for date, times in sorted(attendance_by_date.items(), reverse=True):
        if not times["IN"] and not times["OUT"]:
            continue  

        formatted_attendance.append(
            (
                date,
                {
                    "IN": times["IN"].strftime("%H:%M") if times["IN"] else None,
                    "OUT": times["OUT"].strftime("%H:%M") if times["OUT"] else None,
                },
            )
        )

    return render(
        request,
        "attendance/user_attendance.html",
        {
            "user": user,
            "attendance_data": formatted_attendance,
            "selected_range": day_range,
        },
    )

@login_required
def dashboard(request):
    Attendance = apps.get_model("attendance", "Attendance")
    HariLibur = apps.get_model("attendance", "HariLibur")
    LeaveRequest = apps.get_model("attendance", "LeaveRequest")

    now = timezone.localtime()
    current_time = now.time()
    today = now.date()

    is_weekend = today.weekday() in [5, 6]

    is_custom_holiday = HariLibur.objects.filter(tanggal=today).exists()

    has_overtime_approval = LeaveRequest.objects.filter(
        user=request.user,
        leave_type="lembur",
        status="approved",
        start_date__lte=today,
        end_date__gte=today,
    ).exists()

    non_working_day = is_weekend or is_custom_holiday

    check_in_start, check_in_end = settings.CHECK_IN_TIME_RANGE
    check_out_start, check_out_end = settings.CHECK_OUT_TIME_RANGE

    check_in_record = Attendance.objects.filter(
        user=request.user, check_type="IN", timestamp__date=today
    ).first()

    check_out_record = Attendance.objects.filter(
        user=request.user, check_type="OUT", timestamp__date=today
    ).first()

    show_check_in = (
        (not non_working_day or has_overtime_approval)
        and check_in_start <= current_time <= check_in_end
        and check_in_record is None
    )

    show_check_out = (
        (not non_working_day or has_overtime_approval)
        and check_out_start <= current_time <= check_out_end
        and check_in_record is not None
        and check_out_record is None
    )

    if check_in_record and not check_out_record and current_time > time(18, 0):
        Attendance.objects.create(user=request.user, check_type="OUT")
        messages.info(
            request, "Check Out otomatis dilakukan karena lewat dari jam 18:00."
        )

    history = Attendance.objects.filter(user=request.user).order_by("-timestamp")[:7]
    daftar_libur = None

    if not request.user.is_staff:
        daftar_libur = HariLibur.objects.filter(tanggal__gte=today).order_by("tanggal")

    return render(
        request,
        "attendance/dashboard.html",
        {
            "now": now,
            "check_in_record": check_in_record,
            "check_out_record": check_out_record,
            "show_check_in": show_check_in,
            "show_check_out": show_check_out,
            "history": history,
            "daftar_libur": daftar_libur,
        },
    )


def is_hr(user):
    return user.is_staff


@login_required
@user_passes_test(is_hr)
def delete_libur(request, pk):
    libur = get_object_or_404(HariLibur, pk=pk)
    libur.delete()
    messages.success(request, "Hari libur berhasil dihapus.")
    return redirect("hr_dashboard")


@login_required
@user_passes_test(lambda u: u.is_staff)
@require_POST
def tambah_libur(request):
    HariLibur = apps.get_model("attendance", "HariLibur")
    tanggal = request.POST.get("tanggal")
    keterangan = request.POST.get("keterangan")
    if tanggal and keterangan:
        HariLibur.objects.get_or_create(
            tanggal=tanggal, defaults={"keterangan": keterangan}
        )
        messages.success(request, f"Hari libur tanggal {tanggal} berhasil disimpan.")
    return redirect("hr_dashboard")

@require_POST
@login_required
def check_in(request):
    Attendance = apps.get_model("attendance", "Attendance")
    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    check_in_start, check_in_end = settings.CHECK_IN_TIME_RANGE
    if not (check_in_start <= current_time <= check_in_end):
        messages.error(request, "Check In hanya diperbolehkan antara 08:00 - 09:00.")
        return redirect("dashboard")

    existing = Attendance.objects.filter(
        user=request.user, check_type="IN", timestamp__date=today
    ).first()

    if existing:
        messages.warning(request, "Kamu sudah Check In hari ini.")
    else:
        Attendance.objects.create(user=request.user, check_type="IN",timestamp=timezone.now(), success=True)
        messages.success(request, "Check In berhasil!")

    return redirect("dashboard")

@require_POST
@login_required
def check_out(request):
    Attendance = apps.get_model("attendance", "Attendance")
    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    check_out_start, check_out_end = settings.CHECK_OUT_TIME_RANGE
    if not (check_out_start <= current_time <= check_out_end):
        messages.error(request, "Check Out hanya diperbolehkan antara 17:00 - 18:00.")
        return redirect("dashboard")

    check_in_record = Attendance.objects.filter(
        user=request.user, check_type="IN", timestamp__date=today
    ).first()
    check_out_record = Attendance.objects.filter(
        user=request.user, check_type="OUT", timestamp__date=today
    ).first()

    if not check_in_record:
        messages.error(request, "Kamu belum Check In.")
    elif check_out_record:
        messages.warning(request, "Kamu sudah Check Out hari ini.")
    else:
        Attendance.objects.create(user=request.user, check_type="OUT",timestamp=timezone.now(), success=True)
        messages.success(request, "Check Out berhasil!")

    return redirect("dashboard")

def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            LoginAttempt.objects.create(user=user, success=True)
            return redirect("dashboard")
        else:
            try:
                user_obj = User.objects.get(username=username)
                LoginAttempt.objects.create(
                    user=user_obj, success=False, error_message="Password salah"
                )
            except User.DoesNotExist:
                pass
            return render(
                request,
                "attendance/login.html",
                {"error": "Username atau password salah."},
            )

    return render(request, "attendance/login.html")

def logout_view(request):
    logout(request)
    return render(request, "attendance/login.html")

@login_required
@user_passes_test(is_hr)
def manage_users(request):
    users = User.objects.all()
    return render(request, "attendance/manage_users.html", {"users": users})

@login_required
@user_passes_test(is_hr)
def create_user(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("manage_users")
    else:
        form = UserCreationForm()
    return render(
        request, "attendance/user_form.html", {"form": form, "action": "Tambah"}
    )


@login_required
@user_passes_test(is_hr)
def edit_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if request.method == "POST":
        form = UserChangeForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect("manage_users")
    else:
        form = UserChangeForm(instance=user)
    return render(
        request, "attendance/user_form.html", {"form": form, "action": "Edit"}
    )

@login_required
@user_passes_test(is_hr)
def delete_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if request.method == "POST":
        user.delete()
        return redirect("manage_users")
    return render(request, "attendance/confirm_delete.html", {"user": user})

from .models import LeaveRequest  
from .forms import LeaveRequestForm  

@login_required
def ajukan_cuti_lembur(request):
    if request.user.is_staff:
        return redirect("dashboard")

    if request.method == "POST":
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            cuti = form.save(commit=False)
            cuti.user = request.user
            cuti.save()
            messages.success(request, "Pengajuan berhasil dikirim.")
            return redirect("riwayat_cuti")
    else:
        form = LeaveRequestForm()
    return render(request, "attendance/ajukan_cuti_lembur.html", {"form": form})


@login_required
def riwayat_cuti(request):
    data = LeaveRequest.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "attendance/riwayat_cuti.html", {"data": data})

@login_required
@user_passes_test(is_hr)
def kelola_cuti(request):
    daftar = LeaveRequest.objects.all().order_by("-created_at")
    return render(request, "attendance/kelola_cuti.html", {"daftar": daftar})

@login_required
@user_passes_test(is_hr)
def konfirmasi_cuti(request, pk, action):
    cuti = get_object_or_404(LeaveRequest, pk=pk)
    if action == "approve":
        cuti.status = "approved"
        messages.success(request, f"Cuti {cuti.user.username} disetujui.")
    elif action == "reject":
        cuti.status = "rejected"
        messages.warning(request, f"Cuti {cuti.user.username} ditolak.")
    cuti.save()
    return redirect("kelola_cuti")

@login_required
@user_passes_test(is_hr)
def kelola_cuti(request):
    daftar = LeaveRequest.objects.all().order_by("-created_at")
    jumlah_pending = LeaveRequest.objects.filter(status="pending").count()
    return render(
        request,
        "attendance/kelola_cuti.html",
        {
            "daftar": daftar,
            "jumlah_pending": jumlah_pending,
        },
    )
