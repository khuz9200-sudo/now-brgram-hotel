@echo off
echo Connecting to GitHub repository...

:: 1. Add the remote link
git remote remove origin
git remote add origin https://github.com/khuz9200-sudo/now-brgram-hotel.git

:: 2. Rename local branch to main (standard practice)
git branch -M main

:: 3. Save all changes
echo Saving specific files...
git add .
git commit -m "Upload full hotel system code"

:: 4. Sync with remote (pull the README first to avoid errors)
echo Syncing with GitHub...
git pull origin main --allow-unrelated-histories --no-edit

:: 5. Push everything up
echo Pushing code to GitHub...
git push -u origin main

echo.
echo ============================================
echo DONE! Code should now be on GitHub.
echo Check the website: https://github.com/khuz9200-sudo/now-brgram-hotel
echo ============================================
pause
