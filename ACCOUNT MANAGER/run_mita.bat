@echo off
REM run_mita.bat - Fallback for Windows cmd
SET SCRIPT_DIR=%~dp0
SET PYEXE=

REM Check common uv path
IF EXIST "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.14.5-windows-x86_64-none\Scripts\python.exe" (
  SET PYEXE=%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.14.5-windows-x86_64-none\Scripts\python.exe
) ELSE IF EXIST "%SCRIPT_DIR%venv\Scripts\python.exe" (
  SET PYEXE=%SCRIPT_DIR%venv\Scripts\python.exe
) ELSE (
  SET PYEXE=python
)

echo Running: %PYEXE% "%SCRIPT_DIR%ACCOUNT MANAGER.py"
"%PYEXE%" "%SCRIPT_DIR%ACCOUNT MANAGER.py"
pause
