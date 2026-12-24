@echo off
title Evaluation
cd /d "%~dp0"
call setup.bat || goto end

echo Asking 20 questions with every prompt version. This can take a while.
echo.
".venv\Scripts\python.exe" evaluate.py
:end
echo.
pause
