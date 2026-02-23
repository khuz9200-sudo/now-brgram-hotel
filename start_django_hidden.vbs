Dim objShell, strScript, objFSO

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' مسار مجلد المشروع
strProjectPath = "c:\Users\HP\Desktop\now brgram hotel"

' تشغيل Django Server في الخلفية
strCommand = strProjectPath & "\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001"

' تشغيل العملية بدون عرض النافذة
objShell.Run strCommand, 0, False
