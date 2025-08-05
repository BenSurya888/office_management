from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from attendance.models import Attendance
from faker import Faker
from datetime import timedelta, datetime, time, timezone as dt_timezone
from django.utils import timezone
from django.conf import settings
import pytz

fake = Faker()
JAKARTA = pytz.timezone('Asia/Jakarta')

class Command(BaseCommand):
    help = 'Generate dummy users and attendance records (hanya hari kerja)'

    def handle(self, *args, **kwargs):
        # Hapus semua user biasa & absensi
        User.objects.exclude(is_superuser=True).exclude(is_staff=True).delete()
        Attendance.objects.all().delete()

        # Ambil rentang waktu dari settings
        check_in_start, check_in_end = settings.CHECK_IN_TIME_RANGE
        check_out_start, check_out_end = settings.CHECK_OUT_TIME_RANGE

        def random_datetime_on(date, start, end):
            """Generate aware datetime in Asia/Jakarta timezone and convert to UTC"""
            start_seconds = start.hour * 3600 + start.minute * 60 + start.second
            end_seconds = end.hour * 3600 + end.minute * 60 + end.second
            random_seconds = fake.random_int(start_seconds, end_seconds)
            hour = random_seconds // 3600
            minute = (random_seconds % 3600) // 60
            second = random_seconds % 60
            dt_naive = datetime.combine(date, time(hour, minute, second))
            dt_jakarta = JAKARTA.localize(dt_naive)
            return dt_jakarta.astimezone(dt_timezone.utc)

        # Ambil 90 hari ke belakang (weekday only: Mon-Fri)
        today = timezone.localdate()
        weekday_dates = [
            today - timedelta(days=offset)
            for offset in range(1, 91)
            if (today - timedelta(days=offset)).weekday() < 5  # 0=Mon ... 4=Fri
        ]

        # Buat 10 user dummy
        for i in range(10):
            name = fake.name()
            username = f'user{i+1}'
            email = f'{username}@example.com'
            password = 'password123'
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=name
            )
            self.stdout.write(self.style.SUCCESS(f'✅ Created user: {username}'))

            # Buat data kehadiran dengan kemungkinan alpha
            for date in weekday_dates:
                # 20% kemungkinan user tidak hadir (alpha)
                if fake.random_int(1, 100) <= 20:
                    continue  # Lewati tanggal ini → dianggap alpha

                check_in_time = random_datetime_on(date, check_in_start, check_in_end)
                check_out_time = random_datetime_on(date, check_out_start, check_out_end)

                Attendance.objects.create(
                    user=user,
                    check_type='IN',
                    timestamp=check_in_time,
                    success=True
                )
                Attendance.objects.create(
                    user=user,
                    check_type='OUT',
                    timestamp=check_out_time,
                    success=True
                )

        # Tambahkan akun HR jika belum ada
        if not User.objects.filter(username='admin').exists():
            hr = User.objects.create_user(
                username='admin',
                password='admin',
                first_name='Admin'
            )
            hr.is_staff = True
            hr.save()
            self.stdout.write(self.style.SUCCESS("✅ Akun HR dibuat: admin / admin"))

        self.stdout.write(self.style.SUCCESS("🎉 Dummy data berhasil dibuat!"))
