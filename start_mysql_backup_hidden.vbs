Dim objShell, strScript, objFSO

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' مسار مجلد المشروع
strProjectPath = "c:\Users\HP\Desktop\now brgram hotel"

' مسار السكريبت
strScript = strProjectPath & "\MYSQL_BACKUP.py"

' تشغيل السكريبت في الخلفية بدون نافذة
strCommand = strProjectPath & "\.venv\Scripts\python.exe """ & strScript & """"

' تشغيل العملية بدون عرض النافذة
objShell.Run strCommand, 0, False
