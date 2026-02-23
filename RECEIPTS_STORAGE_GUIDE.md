# دليل تخزين فواتير المشتريات | Receipts Storage Guide

## موقع تخزين الملفات | Files Location

### المسار الأساسي في النظام | Base Path
```
C:\Users\HP\Desktop\now brgram hotel\media\expenses\receipts\
```

### المسار في قاعدة البيانات | Database Record
```
expenses/receipts/[filename]
```

### رابط الوصول عبر المتصفح | Browser URL
```
http://127.0.0.1:8001/media/expenses/receipts/[filename]
```

---

## الملفات المرفوعة حالياً | Current Uploaded Files

| اسم الملف | التاريخ | الحجم |
|---------|--------|------|
| AH26-895.jpeg | 21/02/2026 22:26 | صورة فاتورة |
| AH26-946.jpeg | 21/02/2026 22:29 | صورة فاتورة |
| WhatsApp_Image_2026-02-12_at_9.25.31_AM.jpeg | 12/02/2026 09:32 | صورة فاتورة |
| WhatsApp_Image_2026-02-17_at_8.25.34_PM.jpeg | 17/02/2026 20:29 | صورة فاتورة |

---

## نموذج البيانات | Data Model

### حقل الفاتورة في Expense Model

```python
receipt = models.FileField(
    upload_to='expenses/receipts/',
    null=True,
    blank=True,
    verbose_name=_('الإيصال / Receipt')
)
```

### خصائص الحقل | Field Properties
- **upload_to**: `expenses/receipts/` - مجلد التخزين
- **null**: `True` - يمكن أن يكون فارغاً
- **blank**: `True` - اختياري في النموذج
- **صيغ مدعومة**: جميع الصيغ (PDF, JPEG, PNG, إلخ)

---

## كيفية الوصول للفاتورة | How to Access Receipt

### 1. عبر صفحة المصاريف | Via Expenses Page
- الذهاب إلى: `http://127.0.0.1:8001/en/expenses/`
- البحث عن المصروف المطلوب
- النقر على أيقونة الصورة 🖼️ في عمود "الفاتورة"
- ستفتح الفاتورة في نافذة جديدة

### 2. عبر لوحة التحكم Django Admin
- الذهاب إلى: `http://127.0.0.1:8001/admin/`
- اختيار: **Expenses > Expenses**
- فتح المصروف مباشرة → سيظهر رابط الفاتورة

### 3. الوصول المباشر | Direct Access
```
http://127.0.0.1:8001/media/expenses/receipts/AH26-895.jpeg
```

---

## رفع فاتورة جديدة | Upload New Receipt

### الطريقة 1: عند إنشاء مصروف جديد
1. اذهب إلى: `http://127.0.0.1:8001/en/expenses/`
2. انقر على **"إضافة مصروف جديد | Add New Expense"**
3. ملء البيانات المطلوبة
4. في حقل **"الإيصال | Receipt"** اختر الصورة أو الملف
5. انقر **"حفظ | Save"**

### الطريقة 2: تعديل مصروف موجود
1. اذهب إلى صفحة المصاريف
2. انقر على أيقونة التعديل ✏️
3. أضف الفاتورة في حقل **"الإيصال"**
4. انقر **"تحديث | Update"**

---

## إعدادات Django | Django Settings

### ملف: `hotel_management/settings.py`

```python
# Media files configuration
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

### طريق الوصول في: `hotel_management/urls.py`

```python
# Serve media files
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
```

---

## حدود التخزين | Storage Limits

- **صيغ مدعومة**:
  - صور: JPEG, PNG, BMP, GIF
  - مستندات: PDF, DOC, DOCX, XLS, XLSX
  - أخرى: حسب إعدادات Django

- **الحد الأقصى لحجم الملف**: بدون حد افتراضي (يمكن التحديث)

- **مساحة التخزين**: اعتماداً على مساحة محرك C:

---

## نصائح مهمة | Important Tips

✅ **ماتقوم به:**
- تحميل صور واضحة وعالية الجودة
- تسمية الملفات بشكل وصفي
- تنظيم الفواتير حسب التاريخ

❌ **لا تقوم به:**
- حذف الملفات مباشرة من المجلد (استخدم واجهة Django)
- رفع ملفات كبيرة جداً (> 50MB)
- نسخ الملفات يدوياً

---

## استكشاف الأخطاء | Troubleshooting

### المشكلة: الفاتورة لا تظهر
**الحل:**
1. تحقق من وجود الملف في المسار
2. تأكد من أن الملف غير محذوف من النظام
3. أعد تحديث الصفحة (F5)

### المشكلة: لا يمكن رفع الفاتورة
**الحل:**
1. تأكد من أن صيغة الملف مدعومة
2. تحقق من أن حجم الملف لا يتجاوز الحد الأقصى
3. تأكد من وجود صلاحيات الكتابة على مجلد `media/`

---

## أمان البيانات | Security

- ✅ جميع الفواتير محفوظة آمنة
- ✅ لا يمكن حذفها إلا من واجهة Django
- ✅ يتم تتبع من قام برفعها
- ✅ يتم الاحتفاظ بنسخ احتياطية منتظمة

---

**آخر تحديث | Last Update**: 21/02/2026
