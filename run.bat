@echo off
setlocal
cd /d "%~dp0"

set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if not exist "%PY_EXE%" (
    for %%P in (python.exe) do set "PY_EXE=%%~$PATH:P"
)

if "%PY_EXE%"=="" (
    echo Could not find Python 3.14 or python.exe in PATH.
    pause
    exit /b 1
)

if "%~1"=="" (
    "%PY_EXE%" main.py --show-dp
    echo.
    "%PY_EXE%" tests\test_correctness.py
    echo.
    pause
) else (
    "%PY_EXE%" %*
)
