from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Attendance, LoginAttempt, AttendanceButtonState, AttendanceLog

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('user', 'check_type', 'timestamp', 'success')
    list_filter = ('check_type', 'success', 'timestamp')
    search_fields = ('user__username',)

@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'attempt_time', 'success')
    list_filter = ('success', 'attempt_time')
    search_fields = ('user__username',)

@admin.register(AttendanceButtonState)
class AttendanceButtonStateAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'button_enabled')
    list_filter = ('button_enabled', 'date')
    search_fields = ('user__username',)

@admin.register(AttendanceLog)
class AttendanceLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'result', 'timestamp')
    list_filter = ('result', 'timestamp')
    search_fields = ('user__username',)
