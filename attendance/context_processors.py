# attendance/context_processors.py
from attendance.models import LeaveRequest
from django.contrib.auth.models import AnonymousUser
from .models import LeaveRequest

def notif_pending_cuti(request):
    if request.user.is_authenticated and request.user.is_staff:
        pending_count = LeaveRequest.objects.filter(status="pending").count()
        return {"navbar_pending_count": pending_count}
    return {"navbar_pending_count": 0}
