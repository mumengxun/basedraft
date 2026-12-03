@echo off
setlocal
cd /d "%~dp0.."
title BaseDraft

where python >nul 2>nul
if not "%errorlevel%"=="0" goto try_py
python -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
if not "%errorlevel%"=="0" goto try_py
python start.py %*
goto done

:try_py
where py >nul 2>nul
if not "%errorlevel%"=="0" goto no_python
py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
if not "%errorlevel%"=="0" goto no_python
py -3 start.py %*
goto done

:no_python
echo.
echo   Python 3.10+ was not found.
echo   Install it from https://www.python.org/downloads/
echo   and tick "Add Python to PATH", then double-click this file again.
echo.
pause
exit /b 1

:done
if errorlevel 1 (
  echo.
  echo   BaseDraft exited with an error. See the message above.
  pause
)
