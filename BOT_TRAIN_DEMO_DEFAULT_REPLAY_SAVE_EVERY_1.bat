@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "ROOT=%~dp0"
cd /d "%ROOT%"

if not exist ".venv\Scripts\activate.bat" (
  echo [ERROR] No existe el entorno virtual .venv en esta carpeta.
  echo        Solucion:
  echo        1^) python -m venv .venv
  echo        2^) .venv\Scripts\activate.bat
  echo        3^) pip install -r requirements.txt
  echo.
  pause
  exit /b 1
)

call ".venv\Scripts\activate.bat"
set "PYTHONUNBUFFERED=1"
set "PYTHONIOENCODING=utf-8"

if not exist "logs" mkdir "logs" >nul 2>&1
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "(Get-Date).ToString('yyyy-MM-dd_HH-mm-ss')"`) do set "RUN_TS=%%I"
set "RUN_ID=%RANDOM%%RANDOM%"
set "SCRIPT_NAME=%~n0"
set "LOGFILE=%ROOT%logs\%SCRIPT_NAME%_%RUN_TS%_%RUN_ID%.log"

echo [LOG] Guardando salida completa en:
echo       "%LOGFILE%"
echo.
echo [RUN] python -u main.py --train --demo --replay-save-every 1
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "& { $OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); $env:PYTHONIOENCODING='utf-8'; & python -u main.py --train --demo --replay-save-every 1 2>&1 | Tee-Object -FilePath $env:LOGFILE; exit $LASTEXITCODE }"
set "EC=%ERRORLEVEL%"

echo.
echo [LOG] Archivo generado: "%LOGFILE%"
echo [EXIT] Codigo de salida: %EC%
pause
exit /b %EC%
