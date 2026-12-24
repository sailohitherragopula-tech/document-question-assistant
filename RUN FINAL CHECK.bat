@echo off
title Final check
cd /d "%~dp0"
call setup.bat || goto end

echo Asking the 12 final questions. Use this only when your prompt is finished.
echo.
".venv\Scripts\python.exe" evaluate.py --final
:end
echo.
pause
