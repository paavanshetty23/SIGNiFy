@echo off
rem Sends your project to GitHub. The website then rebuilds itself in a few minutes.
cd /d "%~dp0.."
echo Checking GitHub...
git fetch origin || goto failed
git merge-base --is-ancestor origin/main HEAD || (echo GitHub has changes that are not on this computer. Run "git pull" first. & goto failed)
git add -A || goto failed
git diff --cached --quiet || git commit -m "%~1" 2>nul || git commit -m "Add converted ISL signs, avatar improvements and public website" || goto failed
git push origin HEAD:main || goto failed
echo.
echo Done. Progress: https://github.com/paavanshetty23/SIGNiFy/actions
echo Website:  https://paavanshetty23.github.io/SIGNiFy/
pause
exit /b 0
:failed
echo.
echo It was not published. Copy the message above and send it to Claude.
pause
exit /b 1
