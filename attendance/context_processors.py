# attendance/context_processors.py
from attendance.models import LeaveRequest
from django.contrib.auth.models import AnonymousUser


def jumlah_cuti_pending(request):
    if request.user.is_authenticated and request.user.is_staff:
        jumlah_cuti_pending = LeaveRequest.objects.filter(status="pending").count()
    else:
        jumlah_cuti_pending = 0
    return {"jumlah_cuti_pending": jumlah_cuti_pending}
