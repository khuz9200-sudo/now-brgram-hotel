# خريطة تدفق نظام الصلاحيات

```
┌─────────────────────────────────────────────────────────────────┐
│                  صفحة إدارة المستخدمين                          │
│                    (users_list.html)                            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                    النقر على زر 🛡️
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              جدول الصلاحيات                                      │
│        (permissions_matrix.html + user_permissions_matrix)       │
└────────────────────────────┬────────────────────────────────────┘
                             │
            ┌────────────────┼────────────────┐
            │                │                │
         عرض              تعديل            حفظ
         9 أقسام      الصلاحيات للمستخدم    المتغيرات
            │                │                │
            ▼                ▼                ▼
    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │ Dashboard    │  │  Checkboxes  │  │ Database     │
    │ Users        │  │  Toggle      │  │ Save to JSON │
    │ Guests       │  │  On/Off      │  │              │
    │ Reservations │  │              │  │ Redirect to  │
    │ Invoices     │  │              │  │ Users List   │
    │ Expenses     │  │              │  │              │
    │ Reports      │  │              │  │ Show Success │
    │ Data Mgmt    │  │              │  │ Message      │
    │ Settings     │  │              │  │              │
    └──────────────┘  └──────────────┘  └──────────────┘
```

## مسار معالجة الطلب

### 1️⃣ الوصول إلى الصفحة
```
GET /users/<int:user_id>/permissions-matrix/

التحقق من الصلاحية: check_permission('manage_users')
             ↓
        user_permissions_matrix(request, user_id)
             ↓
    هل المستخدم له صلاحية manage_users؟
        نعم ✓          لا ✗
          │              │
          ▼              ▼
    عرض الصلاحيات   إعادة توجيه للداشبورد
                      مع رسالة خطأ
```

### 2️⃣ تحديث الصلاحيات
```
POST /users/<int:user_id>/permissions-matrix/

    ┌─────────────────────────────┐
    │  جمع البيانات من النموذج     │
    │  (checkbox values)          │
    └─────────────┬───────────────┘
                  │
              التحقق من الدور
                  │
        ┌─────────┴──────────┐
        │                    │
      Admin               Employee/Manager
        │                    │
        ▼                    ▼
   جميع الصلاحيات      الصلاحيات المختارة
        │                    │
        └─────────┬──────────┘
                  │
              ▼
    حفظ إلى JSONField
              │
              ▼
    عرض رسالة نجاح
              │
              ▼
    إعادة توجيه للقائمة
```

## هيكل البيانات في JSONField

```json
{
  "view_dashboard": true,
  "manage_users": false,
  "manage_guests": true,
  "manage_reservations": true,
  "manage_invoices": false,
  "manage_expenses": false,
  "view_reports": true,
  "print_reports": true,
  "export_reports": true,
  "manage_settings": false,
  "delete_data": false,
  "export_data": true,
  "open_invoice_template": false,
  "open_reservation_template": true,
  "open_guest_template": true,
  "open_expense_template": false,
  "open_report_template": true
}
```

## تفاعل الواجهة

### التفاعلات المتقدمة:
```
┌─────────────────────────────────────┐
│   المستخدم ينقر على checkbox       │
└────────────┬────────────────────────┘
             │
             ▼
    ┌───────────────────┐
    │  Check if disabled?│
    │  (Admin user?)    │
    └─────────┬─────────┘
              │
        ┌─────┴────────┐
        │              │
       نعم             لا
        │              │
        ▼              ▼
     تعطيل      التحديث المرئي
              ✓ Check box يصير أزرق
              ✓ Indicator يظهر علامة
              ✓ Smooth animation
```

## أمان النظام

```
┌──────────────────────────────────────┐
│     التحقق من الصلاحيات               │
├──────────────────────────────────────┤
│ 1️⃣ Check if user logged in          │
│    ↓ @login_required decorator       │
│                                      │
│ 2️⃣ Check if user has 'manage_users' │
│    ↓ check_permission() method       │
│                                      │
│ 3️⃣ Check if admin (auto full perms)  │
│    ↓ if user.role == 'admin'        │
│                                      │
│ 4️⃣ Force CSRF token                 │
│    ↓ {% csrf_token %} in form        │
│                                      │
│ 5️⃣ Validate POST data               │
│    ↓ Loop through PERMISSION_LABELS  │
└──────────────────────────────────────┘
```

---

## الخدمات والملفات المستخدمة

| الملف | الغرض |
|------|-------|
| `views.py` | معالج الطلبات + منطق الصلاحيات |
| `models.py` | نموذج User + JSONField permissions |
| `urls.py` | التوجيه |
| `permissions_matrix.html` | التصميم والواجهة |
| `users_list.html` | صفحة القائمة (من هنا ندخل) |

**آخر تحديث:** 2026-02-10
