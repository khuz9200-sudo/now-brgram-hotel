@echo off
REM برنامج بدء النسخ الاحتياطية الساعية للقاعدة البيانات
REM Start Hourly Database Backup

cd /d "c:\Users\HP\Desktop\now brgram hotel"

REM تشغيل السكريبت في الخلفية
REM Run the backup script in background
start "" .\.venv\Scripts\python.exe hourly_backup_to_usb.py

echo.
echo ✅ تم بدء خدمة النسخ الاحتياطية الساعية
echo ✅ Hourly Backup Service Started
echo.
