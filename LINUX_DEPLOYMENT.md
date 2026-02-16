# دليل تثبيت نظام إدارة الفندق على سيرفر Linux (Ubuntu 22.04/24.04)

هذا الدليل يشرح كيفية تشغيل النظام على بيئة إنتاج (Production) باستخدام Linux.

## 1. تحديث السيرفر وتثبيت المتطلبات الأساسية

ادخل على السيرفر ونفذ الأوامر التالية:

```bash
sudo apt update
sudo apt install python3-pip python3-venv python3-dev libpq-dev postgresql postgresql-contrib nginx curl
```

## 2. نقل ملفات المشروع

يمكنك رفع الملفات باستخدام git أو scp. لنفترض أننا سنضع المشروع في مجلد `/var/www/hotel`:

```bash
# إنشاء المجلد
sudo mkdir -p /var/www/hotel
sudo chown -R $USER:$USER /var/www/hotel

# (هنا قم برفع ملفات مشروعك إلى هذا المسار)
cd /var/www/hotel
```

## 3. إعداد البيئة الافتراضية وتثبيت المكتبات

```bash
# إنشاء البيئة الافتراضية
python3 -m venv .venv

# تفعيل البيئة
source .venv/bin/activate

# تثبيت المكتبات (Gunicorn موجود بالفعل في requirements.txt)
pip install -r requirements.txt
```

## 4. إعداد ملف المتغيرات .env

أنشئ ملف `.env` بجانب ملف `manage.py`:

```bash
nano .env
```

ضع المحتوى التالي (عدل القيم حسب حاجتك):

```ini
DEBUG=False
SECRET_KEY=your-secure-secret-key-change-this
ALLOWED_HOSTS=your_domain.com,your_server_ip
# إذا كنت ستستخدم SQLite كما في النسخة الحالية:
# لا تحتاج لإعداد DATABASE_URL
```

ثم احفظ الملف (`Ctrl+X` ثم `Y` ثم `Enter`).

## 5. تجهيز قاعدة البيانات والملفات الثابتة

```bash
# تطبيق الترحيلات
python manage.py migrate

# تجميع الملفات الثابتة (CSS, JS) ليقرأها Nginx
python manage.py collectstatic --noinput

# إنشاء مستخدم مسؤول
python manage.py createsuperuser
```

## 6. إعداد خدمة Gunicorn (للتشغيل التلقائي)

سنقوم بإنشاء ملف خدمة في systemd ليعمل النظام في الخلفية ويعيد تشغيل نفسه عند إعادة تشغيل السيرفر.

```bash
sudo nano /etc/systemd/system/hotel.service
```

الصق المحتوى التالي (تأكد من تعديل المسارات واسم المستخدم):

```ini
[Unit]
Description=Hotel Management Gunicorn Daemon
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/var/www/hotel
ExecStart=/var/www/hotel/.venv/bin/gunicorn --access-logfile - --workers 3 --bind unix:/var/www/hotel/hotel.sock hotel_management.wsgi:application

[Install]
WantedBy=multi-user.target
```
*ملاحظة: استبدل `ubuntu` باسم المستخدم الخاص بك على السيرفر.*

تفعيل وتشغيل الخدمة:

```bash
sudo systemctl start hotel
sudo systemctl enable hotel
```

تحقق من الحالة:
```bash
sudo systemctl status hotel
```

## 7. إعداد Nginx (Reverse Proxy)

نقوم بإنشاء ملف إعداد للموقع:

```bash
sudo nano /etc/nginx/sites-available/hotel
```

الصق المحتوى التالي:

```nginx
server {
    listen 80;
    server_name your_domain.com your_server_ip;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    # مسار الملفات الثابتة (CSS/JS)
    location /static/ {
        root /var/www/hotel;
    }

    # مسار ملفات الميديا (الصور المرفوعة)
    location /media/ {
        root /var/www/hotel;
    }

    # توجيه الطلبات إلى Gunicorn
    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/hotel/hotel.sock;
    }
}
```

تفعيل الإعداد:

```bash
sudo ln -s /etc/nginx/sites-available/hotel /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx
```

## 8. تعديل التصاريح (Permissions)

للسماح برفع الصور والتعامل مع قاعدة البيانات SQLite:

```bash
# تصريح الكتابة لمجلد media وقاعدة البيانات
sudo chown -R ubuntu:www-data /var/www/hotel/media
sudo chown ubuntu:www-data /var/www/hotel/db.sqlite3
sudo chmod 775 /var/www/hotel/media
sudo chmod 664 /var/www/hotel/db.sqlite3
# التأكد من صلاحية الكتابة في المجلد الأب لقاعدة البيانات
sudo chmod 775 /var/www/hotel
```

## 9. التعديلات المطلوبة في الكود (مهم!)

في ملف `hotel_management/settings.py`، تأكد أنك تستخدم `MEDIA_ROOT` و `STATIC_ROOT` بشكل صحيح.

```python
import os

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
```

---
الآن يجب أن يعمل الموقع عند زيارة عنوان الـ IP الخاص بالسيرفر!
