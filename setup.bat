@echo off
rem Used by START.bat and RUN EVALUATION.bat. Prepares Python inside this folder.
if exist ".venv\ready.txt" exit /b 0

set "PYTHON="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PYTHON=py -3"
if not defined PYTHON python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PYTHON=python"
if not defined PYTHON (
    echo Python 3.10 or newer was not found.
    echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
    exit /b 1
)

echo First start: preparing the project. This happens only once.
%PYTHON% -m venv .venv || exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || exit /b 1
echo ready> ".venv\ready.txt"
exit /b 0
