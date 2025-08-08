from django.urls import path
from .views import (dashboard,check_in,check_out,login_view,hr_dashboard,logout_view,manage_users,create_user,edit_user,delete_user,user_attendance,report_absen,ajukan_cuti_lembur,kelola_cuti,riwayat_cuti,konfirmasi_cuti,tambah_libur,fetch_libur_api,delete_libur, export_attendance_all, export_attendance_user, import_attendance_excel)

urlpatterns = [
    path("", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("dashboard/", dashboard, name="dashboard"),
    path("dashboard/hr/libur/delete/<int:pk>/", delete_libur, name="delete_libur"),
    path("dashboard/hr/users/", manage_users, name="manage_users"),
    path("dashboard/hr/users/create/", create_user, name="create_user"),
    path("dashboard/hr/users/edit/<int:user_id>/", edit_user, name="edit_user"),
    path("dashboard/hr/users/delete/<int:user_id>/", delete_user, name="delete_user"),
    path("dashboard/hr/", hr_dashboard, name="hr_dashboard"),
    path("check-in/", check_in, name="check_in"),
    path("check-out/", check_out, name="check_out"),
    path("dashboard/hr/users/<int:user_id>/attendance/",user_attendance,name="user_attendance"),
    path("dashboard/hr/report/", report_absen, name="report_absen"),
    path("cuti_lembur/ajukan/", ajukan_cuti_lembur, name="ajukan_cuti_lembur"),
    path("cuti/riwayat/", riwayat_cuti, name="riwayat_cuti"),
    path("cuti/hr/", kelola_cuti, name="kelola_cuti"),
    path("cuti/konfirmasi/<int:pk>/<str:action>/",konfirmasi_cuti,name="konfirmasi_cuti",),
    path("import-libur-api/", fetch_libur_api, name="fetch_libur_api"),
    path("tambah-libur/", tambah_libur, name="tambah_libur"),
    path("dashboard/hr/export-all/", export_attendance_all, name="export_attendance_all"),
    path("dashboard/hr/export-user/<int:user_id>/", export_attendance_user, name="export_attendance_user"),
    path("dashboard/hr/import/", import_attendance_excel, name="import_attendance_excel"),
]
