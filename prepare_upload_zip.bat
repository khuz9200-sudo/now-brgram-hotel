@echo off
echo Packing files for PythonAnywhere...

:: Create a temporary directory
if exist temp_cloud_pack rd /s /q temp_cloud_pack
mkdir temp_cloud_pack

:: Copy project files
echo Copying core files...
xcopy /E /I /Y "hotel_management" "temp_cloud_pack\hotel_management"
xcopy /E /I /Y "core" "temp_cloud_pack\core"
xcopy /E /I /Y "accounts" "temp_cloud_pack\accounts"
xcopy /E /I /Y "guests" "temp_cloud_pack\guests"
xcopy /E /I /Y "reservations" "temp_cloud_pack\reservations"
xcopy /E /I /Y "invoices" "temp_cloud_pack\invoices"
xcopy /E /I /Y "expenses" "temp_cloud_pack\expenses"
xcopy /E /I /Y "reports" "temp_cloud_pack\reports"
xcopy /E /I /Y "payroll" "temp_cloud_pack\payroll"
xcopy /E /I /Y "static" "temp_cloud_pack\static"
xcopy /E /I /Y "templates" "temp_cloud_pack\templates"
xcopy /E /I /Y "locale" "temp_cloud_pack\locale"

:: Copy individual files
copy "manage.py" "temp_cloud_pack\"
copy "requirements.txt" "temp_cloud_pack\"
copy "data.json" "temp_cloud_pack\"
copy "Procfile" "temp_cloud_pack\"
copy "db.sqlite3" "temp_cloud_pack\"

:: Create a simple install script for the cloud
echo echo Installing requirements... > temp_cloud_pack\install_cloud.sh
echo pip install -r requirements.txt >> temp_cloud_pack\install_cloud.sh
echo echo. >> temp_cloud_pack\install_cloud.sh
echo echo Migrating database... >> temp_cloud_pack\install_cloud.sh
echo python manage.py migrate >> temp_cloud_pack\install_cloud.sh
echo echo. >> temp_cloud_pack\install_cloud.sh
echo echo Loading data... >> temp_cloud_pack\install_cloud.sh
echo python manage.py loaddata data.json >> temp_cloud_pack\install_cloud.sh
echo echo. >> temp_cloud_pack\install_cloud.sh
echo echo Collecting static files... >> temp_cloud_pack\install_cloud.sh
echo python manage.py collectstatic --noinput >> temp_cloud_pack\install_cloud.sh
echo echo. >> temp_cloud_pack\install_cloud.sh
echo echo DONE! Your hotel system is ready. >> temp_cloud_pack\install_cloud.sh

:: Zip it (using PowerShell to avoid external tools)
echo Zipping files...
powershell Compress-Archive -Path temp_cloud_pack\* -DestinationPath hotel_upload.zip -Force

:: Cleanup
rd /s /q temp_cloud_pack

echo.
echo ========================================================
echo SUCCESS! File created: hotel_upload.zip
echo.
echo Upload this file to PythonAnywhere 'Files' tab.
echo ========================================================
pause
