Set objShell = CreateObject("WScript.Shell")
objShell.Run "cmd.exe /c cd /d ""C:\Users\HP\Desktop\now brgram hotel"" && "".\.venv\Scripts\python.exe"" manage.py runserver 0.0.0.0:8001", 0, False
