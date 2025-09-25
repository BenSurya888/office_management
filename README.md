# 🏢 Django Attendance Management System  

A Django-based attendance management system that supports **Check In / Check Out**, holiday management, leave & overtime requests, attendance import/export, and HR dashboard.  

## ✨ Features  

✅ **Authentication & Role Management**  
- User login/logout.  
- Role-based access control: **Employee** & **HR/Admin**.  

✅ **Attendance**  
- Check In & Check Out with configurable time ranges (default 08:00–09:00 & 17:00–18:00).  
- Auto Check Out after 18:00 if the user forgets.  
- Attendance history per user.  

✅ **Holiday Management**  
- HR can manually add holidays.  
- Automatically import national holidays from [api-harilibur.vercel.app](https://api-harilibur.vercel.app/).  
- Hide Check In/Out buttons on weekends or holidays.  

✅ **Leave & Overtime Requests**  
- Employees can submit leave and overtime requests.  
- HR can approve/reject requests with status tracking.  

✅ **Reports & Recap**  
- Export all employee attendance to Excel (detailed + summary).  
- Export attendance for a specific user to Excel.  
- Import attendance from Excel.  
- Monthly Alpha (absence) recap.  

✅ **HR Dashboard**  
- View holiday list, employee list, and pending requests.  
- Manage users (add/edit/delete).  

---

## 🛠️ Tech Stack  

- **Backend**: [Django](https://www.djangoproject.com/) 4.x  
- **Database**: SQLite / PostgreSQL (optional)  
- **Frontend**: HTML + Bootstrap  
- **Additional Libraries**:  
  - `openpyxl` → Excel export/import  
  - `requests` → API consumption for holidays  
  - `django.contrib.messages` → Notifications  

---

## 📦 Installation  

1. **Clone the repository**  
```bash
git clone https://github.com/username/attendance-management.git
cd attendance-management
