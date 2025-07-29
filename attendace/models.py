from django.db import models
from django.contrib.auth.models import User

class Attendance(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField(auto_now_add=True)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.date}"
# Create your models here.
class Attendance(models.Model):
    CHECK_TYPE_CHOICE = [
        ('IN', 'Check In'),
        ('OUT', 'Check Out'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    check_type = models.CharField(max_length=3, choices=CHECK_TYPE_CHOICE)
    time_stamp = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.check_type} at {self.time_stamp}"
    
    
class LoginAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    attempt_time = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {'Success' if self.success else 'Failed'} at {self.attempt_time}"
