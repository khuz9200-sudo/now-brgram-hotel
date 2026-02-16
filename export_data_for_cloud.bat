@echo off
echo Preparing data for cloud migration...
call .venv\Scripts\activate

echo Installing necessary libraries for dump...
pip install dj-database-url

echo Dumping data to data.json...
python manage.py dumpdata --exclude auth.permission --exclude contenttypes --indent 2 > data.json

echo.
echo Data dump complete! File created: data.json
echo.
echo Please commit this file to your repository to deploy it to Render.
echo On Render, you will run: python manage.py loaddata data.json
pause
