@echo off
setlocal DisableDelayedExpansion
title AI Content Studio
cd /d "%~dp0" || goto failed
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "VENV=.venv\Scripts\python.exe"
if exist "%VENV%" goto ready
echo Looking for 64-bit Python 3.12 or 3.11...
call :findpython
if not errorlevel 1 goto ready
where winget.exe >nul 2>nul || goto needpython
echo Installing Python 3.12 for your account with Windows Package Manager...
winget install --id Python.Python.3.12 --exact --source winget --architecture x64 --scope user
call :findpython
if errorlevel 1 goto needpython

:ready
"%VENV%" -u startup.py %1
if errorlevel 1 goto failed
if /i "%~1"=="--setup" pause
exit /b 0

:findpython
for %%V in (3.12 3.11) do (
    py -%%V -c "import sys; assert sys.maxsize > 2**32" >nul 2>nul && (
        py -%%V -m venv .venv && exit /b 0
    )
)
for %%V in (312 311) do (
    for %%P in ("%LocalAppData%\Programs\Python\Python%%V\python.exe" "%ProgramFiles%\Python%%V\python.exe") do (
        if exist "%%~fP" (
            "%%~fP" -m venv .venv && exit /b 0
        )
    )
)
exit /b 1

:needpython
echo Install Python 3.12 x64 from https://www.python.org/downloads/windows/ and reopen Start Studio.
:failed
echo Studio could not start. Read the error above and see docs\WINDOWS.md.
pause
exit /b 1
