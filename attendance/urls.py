from django.urls import path
from .views import dashboard, check_in, check_out, login_view, hr_dashboard, logout_view

urlpatterns = [
    path('', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('dashboard/', dashboard, name='dashboard'),
    path('dashboard/hr/', hr_dashboard, name='hr_dashboard'),
    path('check-in/', check_in, name='check_in'),
    path('check-out/', check_out, name='check_out'),
]
