@echo off
title Document Question Assistant
cd /d "%~dp0"
call setup.bat || goto problem

echo.
echo The page will open in your browser. Keep this window open while you use it.
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
goto end

:problem
echo.
echo The project could not start. Read the message above.
:end
pause
