# دليل استيراد البيانات من Excel
# Guide for Importing Data from Excel

## نظرة عامة / Overview

هذا السكريبت يسمح لك باستيراد بيانات النزلاء والحجوزات والفواتير من ملف Excel إلى قاعدة بيانات الفندق.

This script allows you to import guests, reservations, and invoices data from an Excel file into the hotel database.

## المتطلبات / Requirements

تأكد من تثبيت المكتبات التالية:
```bash
pip install pandas openpyxl
```

## تنسيق ملف Excel / Excel File Format

### الأعمدة الإلزامية (Required Columns):

| العربية | English | الوصف / Description | مثال / Example |
|---------|---------|-------------------|----------------|
| الاسم | name_ar | اسم النزيل بالعربية | أحمد محمد |
| الهاتف | phone | رقم الهاتف | 0501234567 |
| رقم_الهوية | id_number | رقم الهوية أو الجواز | 1234567890 |
| رقم_الغرفة | room_number | رقم الغرفة | 101 |

### الأعمدة الاختيارية (Optional Columns):

#### بيانات النزيل (Guest Information):
| العربية | English | القيم الممكنة / Possible Values | افتراضي / Default |
|---------|---------|-------------------------------|------------------|
| الاسم_انجليزي | name_en | نص | - |
| الجنس | gender | male, female | male |
| الجنسية | nationality | Saudi Arabia, Egypt, etc. | Saudi Arabia |
| نوع_الهوية | id_type | national_id, passport, residence | national_id |
| القبيلة | tribe | نص | - |
| البريد | email | email@example.com | - |
| العنوان | address | نص | - |
| تاريخ_الميلاد | date_of_birth | 1990-01-15 | - |
| تاريخ_اصدار_الهوية | id_issue_date | 2020-01-01 | - |
| تاريخ_انتهاء_الهوية | id_expiry_date | 2030-01-01 | - |

#### بيانات الحجز (Reservation Information):
| العربية | English | القيم الممكنة / Possible Values | افتراضي / Default |
|---------|---------|-------------------------------|------------------|
| تاريخ_الدخول | check_in | 2026-02-10 14:00 | الآن / Now |
| تاريخ_الخروج | check_out | 2026-02-12 | - |
| نوع_الحجز | booking_type | night, hourly_5 | night |
| السعر_اليومي | price_per_day | 200.00 | سعر الغرفة / Room price |
| عدد_النزلاء | number_of_guests | 1, 2, 3, etc. | 1 |
| الخصم | discount | 50.00 | 0 |
| طريقة_الدفع | payment_method | cash, visa, bank_transfer | cash |

#### بيانات الفاتورة (Invoice Information):
| العربية | English | القيم الممكنة / Possible Values | افتراضي / Default |
|---------|---------|-------------------------------|------------------|
| رقم_الفاتورة | invoice_number | INV-000001 | تلقائي / Auto |
| نوع_الفاتورة | invoice_type | daily, monthly, quotation | daily |
| اللغة | language | ar, en | ar |
| تاريخ_الفاتورة | invoice_date | 2026-02-10 | اليوم / Today |
| تاريخ_الاستحقاق | due_date | 2026-02-17 | - |
| نسبة_الضريبة | tax_percentage | 15 | 15 |
| الفندق | hotel_choice | hotel1, hotel2 | hotel1 |

## صيغ التاريخ المدعومة / Supported Date Formats

- `YYYY-MM-DD` (2026-02-10)
- `DD/MM/YYYY` (10/02/2026)
- `DD-MM-YYYY` (10-02-2026)
- `YYYY/MM/DD` (2026/02/10)

## كيفية الاستخدام / How to Use

### 1. تحضير ملف Excel / Prepare Excel File

قم بإنشاء ملف Excel يحتوي على البيانات بالأعمدة المذكورة أعلاه. يمكنك استخدام الأسماء العربية أو الإنجليزية للأعمدة.

Create an Excel file with the columns mentioned above. You can use either Arabic or English column names.

### 2. تشغيل السكريبت / Run the Script

#### استيراد مع إنشاء الفواتير (Import with invoices):
```bash
python import_from_excel.py data.xlsx
```

#### استيراد بدون إنشاء الفواتير (Import without invoices):
```bash
python import_from_excel.py data.xlsx --no-invoices
```

## مثال على ملف Excel / Excel File Example

### مثال 1: حجز بسيط / Example 1: Simple Booking

| الاسم | الهاتف | رقم_الهوية | رقم_الغرفة | تاريخ_الدخول | تاريخ_الخروج | السعر_اليومي |
|-------|---------|------------|------------|--------------|--------------|---------------|
| أحمد محمد | 0501234567 | 1234567890 | 101 | 2026-02-10 | 2026-02-12 | 200.00 |
| سارة علي | 0559876543 | 9876543210 | 102 | 2026-02-10 | 2026-02-11 | 150.00 |

### مثال 2: حجز كامل البيانات / Example 2: Complete Booking

| الاسم | الهاتف | رقم_الهوية | الجنسية | رقم_الغرفة | تاريخ_الدخول | تاريخ_الخروج | السعر_اليومي | الخصم | طريقة_الدفع |
|-------|---------|------------|----------|------------|--------------|--------------|---------------|-------|--------------|
| خالد عبدالله | 0551112233 | 2345678901 | Saudi Arabia | 201 | 2026-02-10 14:00 | 2026-02-15 | 300.00 | 50.00 | visa |

## ملاحظات مهمة / Important Notes

1. **التحقق من النزلاء الموجودين**: السكريبت يتحقق من وجود النزيل برقم الهوية أو رقم الهاتف قبل إنشاء نزيل جديد.
   
   **Existing Guests Check**: The script checks if a guest exists by ID number or phone before creating a new guest.

2. **الغرف**: تأكد من أن الغرف موجودة في قاعدة البيانات قبل الاستيراد.
   
   **Rooms**: Make sure rooms exist in the database before importing.

3. **المباني**: إذا لم يتم تحديد رمز المبنى، سيتم استخدام أول مبنى متاح.
   
   **Buildings**: If building code is not specified, the first available building will be used.

4. **رقم الفاتورة**: إذا لم يتم تحديد رقم الفاتورة، سيتم توليده تلقائياً.
   
   **Invoice Number**: If invoice number is not specified, it will be auto-generated.

5. **الأخطاء**: في حالة حدوث خطأ في صف معين، سيتم تخطيه والاستمرار في باقي الصفوف.
   
   **Errors**: If an error occurs in a specific row, it will be skipped and the script will continue with remaining rows.

## استكشاف الأخطاء / Troubleshooting

### خطأ: "Missing required fields"
تأكد من وجود الأعمدة الإلزامية: الاسم، الهاتف، رقم_الهوية، رقم_الغرفة

Make sure required columns exist: name_ar, phone, id_number, room_number

### خطأ: "Room not found"
تأكد من أن الغرفة موجودة في قاعدة البيانات

Make sure the room exists in the database

### خطأ: "No building found"
تأكد من وجود مبنى واحد على الأقل في قاعدة البيانات

Make sure at least one building exists in the database

### خطأ: "Module not found: pandas"
قم بتثبيت المكتبة المطلوبة:
```bash
pip install pandas openpyxl
```

## أمثلة إضافية / Additional Examples

### إنشاء ملف Excel نموذجي باستخدام Python:
```python
import pandas as pd

data = {
    'الاسم': ['أحمد محمد', 'سارة علي', 'خالد عبدالله'],
    'الهاتف': ['0501234567', '0559876543', '0551112233'],
    'رقم_الهوية': ['1234567890', '9876543210', '2345678901'],
    'الجنسية': ['Saudi Arabia', 'Saudi Arabia', 'Saudi Arabia'],
    'رقم_الغرفة': ['101', '102', '201'],
    'تاريخ_الدخول': ['2026-02-10 14:00', '2026-02-10 14:00', '2026-02-11 14:00'],
    'تاريخ_الخروج': ['2026-02-12', '2026-02-11', '2026-02-15'],
    'السعر_اليومي': [200.00, 150.00, 300.00],
    'الخصم': [0, 0, 50.00],
    'طريقة_الدفع': ['cash', 'cash', 'visa']
}

df = pd.DataFrame(data)
df.to_excel('example_data.xlsx', index=False)
print("تم إنشاء ملف example_data.xlsx")
```

## الدعم / Support

في حالة وجود أي مشاكل أو استفسارات، يرجى مراجعة ملف السكريبت `import_from_excel.py`
