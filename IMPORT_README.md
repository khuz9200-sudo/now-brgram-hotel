# استيراد البيانات من Excel - دليل سريع
# Import Data from Excel - Quick Guide

## الملفات التي تم إنشاؤها / Generated Files:

1. **`sample_import_data.xlsx`** - ملف مثال يحتوي على 5 سجلات نموذجية
2. **`import_template.xlsx`** - قالب فارغ لإدخال بياناتك
3. **`import_from_excel.py`** - السكريبت الرئيسي للاستيراد
4. **`create_excel_template.py`** - لإنشاء ملفات Excel جديدة

## خطوات الاستخدام السريعة / Quick Usage:

### الطريقة الأولى: استخدام الملف النموذجي
```bash
# 1. افتح ملف sample_import_data.xlsx وعدله حسب بياناتك
# 2. شغل الأمر:
python import_from_excel.py sample_import_data.xlsx
```

### الطريقة الثانية: استخدام القالب الفارغ
```bash
# 1. افتح ملف import_template.xlsx
# 2. أدخل بياناتك (الأعمدة الإلزامية: الاسم، الهاتف، رقم_الهوية، رقم_الغرفة)
# 3. احذف الأعمدة التي لا تحتاجها
# 4. شغل الأمر:
python import_from_excel.py import_template.xlsx
```

### الطريقة الثالثة: استخدام ملفك الخاص
```bash
python import_from_excel.py your_file.xlsx
```

## الأعمدة الإلزامية / Required Columns:

| العربية | English | مثال |
|---------|---------|------|
| الاسم | name_ar | أحمد محمد |
| الهاتف | phone | 0501234567 |
| رقم_الهوية | id_number | 1234567890 |
| رقم_الغرفة | room_number | 101 |

## خيارات متقدمة / Advanced Options:

### استيراد بدون إنشاء فواتير:
```bash
python import_from_excel.py data.xlsx --no-invoices
```

### إعادة إنشاء القوالب:
```bash
python create_excel_template.py
```

## ملاحظات مهمة / Important Notes:

✅ تأكد من أن الغرف موجودة في النظام قبل الاستيراد
✅ يمكنك استخدام الأسماء العربية أو الإنجليزية للأعمدة
✅ السكريبت يتحقق من النزلاء الموجودين ولا يكرر السجلات
✅ في حالة وجود خطأ في صف، سيتم تخطيه والاستمرار

## أمثلة على تنسيق البيانات / Data Format Examples:

### التواريخ:
- ✅ 2026-02-10
- ✅ 10/02/2026
- ✅ 2026-02-10 14:00

### الأرقام:
- ✅ 200.00
- ✅ 200
- ❌ 200 ريال (احذف النص)

### الجنسية:
- ✅ Saudi Arabia
- ✅ Egypt
- ✅ United Arab Emirates

### طريقة الدفع:
- ✅ cash
- ✅ visa
- ✅ bank_transfer

## روابط مفيدة / Useful Links:

📖 للتفاصيل الكاملة، راجع: [IMPORT_GUIDE.md](IMPORT_GUIDE.md)

## مثال عملي / Practical Example:

لاستيراد 100 نزيل من ملف Excel:

```bash
# 1. افتح import_template.xlsx
# 2. أدخل 100 صف بالبيانات التالية لكل صف:
#    - الاسم، الهاتف، رقم_الهوية، رقم_الغرفة (إلزامي)
#    - أي معلومات إضافية تريدها (اختياري)
# 3. احفظ الملف باسم "guests_feb_2026.xlsx"
# 4. شغل:
python import_from_excel.py guests_feb_2026.xlsx
```

## استكشاف الأخطاء / Troubleshooting:

### "Missing required fields"
➜ تأكد من وجود: الاسم، الهاتف، رقم_الهوية، رقم_الغرفة

### "Room not found"  
➜ تأكد من إنشاء الغرفة في النظام أولاً

### "Module not found: pandas"
➜ شغل: `pip install pandas openpyxl`
