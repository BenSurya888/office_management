from django.db import models
from django.contrib.auth.models import User


class Attendance(models.Model):
    CHECK_TYPE_CHOICES = [
        ("IN", "Check In"),
        ("OUT", "Check Out"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    check_type = models.CharField(max_length=3, choices=CHECK_TYPE_CHOICES)
    timestamp = models.DateTimeField()
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "timestamp"]),
        ]
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.user.username} - {self.get_check_type_display()} at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"


class LoginAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    attempt_time = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {'Success' if self.success else 'Failed'} at {self.attempt_time.strftime('%Y-%m-%d %H:%M:%S')}"


class AttendanceButtonState(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    date = models.DateField(auto_now_add=True)
    button_enabled = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - {'Enabled' if self.button_enabled else 'Disabled'} on {self.date}"


class AttendanceLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=20)
    result = models.CharField(
        max_length=10, choices=[("SUCCESS", "Success"), ("FAILED", "Failed")]
    )
    timestamp = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["user", "timestamp"])]

    def __str__(self):
        return f"{self.user.username} - {self.action} ({self.result}) at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"


class LeaveRequest(models.Model):
    LEAVE_TYPE_CHOICES = [
        ("cuti", "Cuti"),
        ("lembur", "Lembur"),
    ]

    STATUS_CHOICES = [
        ("pending", "Menunggu"),
        ("approved", "Disetujui"),
        ("rejected", "Ditolak"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    leave_type = models.CharField(
        max_length=10, choices=LEAVE_TYPE_CHOICES, default="cuti"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    start_time = models.TimeField(null=True, blank=True)  # untuk lembur
    end_time = models.TimeField(null=True, blank=True)  # untuk lembur
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)


class HariLibur(models.Model):
    tanggal = models.DateField(unique=True)
    keterangan = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.tanggal} - {self.keterangan}"
