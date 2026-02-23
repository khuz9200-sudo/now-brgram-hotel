<<<<<<< HEAD
# 🏨 نظام إدارة فندق برجرام | Brgram Hotel Management System

نظام إدارة فندق متكامل يعمل على الويب باستخدام Django مع دعم كامل للغتين العربية والإنجليزية.

## ✨ المميزات الرئيسية | Main Features

### 1️⃣ البنية العامة | General Structure
- ✅ نظام ويب متكامل (Web-based)
- ✅ دعم لغتين: العربية والإنجليزية (واجهة - فواتير - تقارير)
- ✅ دعم مبنيين بنظام محاسبة مركزية
- ✅ إمكانية الفصل أو المركزية في الفواتير والتقارير
- ✅ تصميم متجاوب (Responsive) يعمل على جميع الأجهزة

### 2️⃣ إدارة المستخدمين والصلاحيات | User Management
- 👤 ثلاثة أدوار: مدير النظام - مسؤول النظام - موظف
- 🔐 نظام صلاحيات متقدم قابل للتخصيص
- 📝 سجل تدقيق شامل لجميع العمليات (Audit Log)
- ⚙️ التحكم الكامل في إظهار/إخفاء الميزات

### 3️⃣ إدارة النزلاء | Guest Management
- 📋 حفظ بيانات كاملة للنزلاء
- 🔍 محرك بحث متقدم (رقم الهاتف - رقم الهوية - الاسم)
- 📊 سجل كامل لحجوزات كل نزيل

### 4️⃣ الفواتير | Invoicing
- 🧾 فواتير يومية وشهرية
- 🌐 دعم اللغتين في الفواتير
- 💰 عروض أسعار (Quotations)
- 🏢 فواتير منفصلة أو مركزية

### 5️⃣ المصاريف والمحاسبة | Expenses & Accounting
- 💵 نظام محاسبي مركزي
- 📑 تسجيل جميع المصاريف
- 🏛️ إدارة الرسوم البلدية
- 📊 تقارير مالية شاملة

### 6️⃣ التقارير | Reports
- 📈 تقارير النزلاء (يومية - شهرية)
- 💰 تقارير مالية مفصلة
- 🏢 تقارير منفصلة أو مركزية
- 📥 إمكانية التصدير

### 7️⃣ الإعدادات | Settings
- ⚙️ صفحة إعدادات شاملة
- 🌍 التحكم في اللغة الافتراضية
- 🏢 معلومات الشركة
- 💳 إعدادات الضرائب والرسوم

## 🛠️ التقنيات المستخدمة | Technologies Used

- **Backend**: Django 4.2.9
- **Database**: PostgreSQL / SQLite (للتطوير)
- **Frontend**: Bootstrap 5 (RTL Support)
- **Icons**: Font Awesome 6
- **Task Queue**: Celery + Redis
- **PDF Generation**: ReportLab / WeasyPrint
- **Excel Export**: openpyxl / xlsxwriter

## 📦 التثبيت | Installation

### المتطلبات | Requirements
- Python 3.8+
- PostgreSQL (اختياري)
- Redis (للمهام الخلفية)

### خطوات التثبيت | Installation Steps

1. **استنساخ المشروع | Clone the project**
```bash
git clone <repository-url>
cd "now brgram hotel"
```

2. **إنشاء بيئة افتراضية | Create virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. **تثبيت المتطلبات | Install requirements**
```bash
pip install -r requirements.txt
```

4. **إعداد ملف البيئة | Setup environment file**
```bash
# انسخ ملف .env.example إلى .env
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac

# قم بتعديل الإعدادات في ملف .env
```

5. **إنشاء قاعدة البيانات | Create database**
```bash
python manage.py makemigrations
python manage.py migrate
```

6. **إنشاء مستخدم مدير | Create superuser**
```bash
python manage.py createsuperuser
```

7. **جمع الملفات الثابتة | Collect static files**
```bash
python manage.py collectstatic
```

8. **تشغيل الخادم | Run server**
```bash
python manage.py runserver
```

9. **الوصول للنظام | Access the system**
```
http://localhost:8000
```

## 📊 هيكل قاعدة البيانات | Database Structure

### الجداول الرئيسية | Main Tables

1. **User** - المستخدمون
2. **Building** - المباني
3. **Room** - الغرف
4. **Guest** - النزلاء
5. **Reservation** - الحجوزات
6. **Invoice** - الفواتير
7. **InvoiceItem** - بنود الفاتورة
8. **Expense** - المصاريف
9. **ExpenseCategory** - فئات المصاريف
10. **MunicipalFee** - الرسوم البلدية
11. **SystemSettings** - إعدادات النظام
12. **AuditLog** - سجل التدقيق

## 🔐 الصلاحيات الافتراضية | Default Permissions

### مدير النظام | System Admin
- ✅ جميع الصلاحيات

### مسؤول النظام | Manager
- ✅ إدارة النزلاء والحجوزات
- ✅ إدارة الفواتير والمصاريف
- ✅ عرض التقارير
- ❌ إدارة المستخدمين والإعدادات

### موظف | Employee
- ✅ إدارة النزلاء والحجوزات
- ❌ الفواتير والمصاريف والتقارير

## 🌐 دعم اللغات | Language Support

النظام يدعم اللغتين العربية والإنجليزية بشكل كامل:
- واجهة المستخدم
- الفواتير
- التقارير
- رسائل النظام

## 📱 التصميم المتجاوب | Responsive Design

- ✅ يعمل على الحواسيب المكتبية
- ✅ يعمل على الأجهزة اللوحية
- ✅ يعمل على الهواتف المحمولة

## 🚀 الإنتاج | Production Deployment

### استخدام Gunicorn
```bash
gunicorn hotel_management.wsgi:application --bind 0.0.0.0:8000
```

### استخدام Nginx (موصى به)
راجع ملف `nginx.conf.example` للإعدادات

## 🔒 الأمان | Security

- ✅ CSRF Protection
- ✅ XSS Protection
- ✅ SQL Injection Protection
- ✅ Password Hashing
- ✅ Session Security
- ✅ Audit Logging

## 📝 الترخيص | License

هذا المشروع مملوك لفندق برجرام.

## 👨‍💻 المطور | Developer

تم تطويره بواسطة خبير Python & Django

## 📞 الدعم | Support

للدعم الفني، يرجى التواصل مع فريق التطوير.

=======
# now-brgram-hotel
Hotel
>>>>>>> 9a810ac672cc2b6064e990eec6da9b3b1fca0cb6
