@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "ROOT=%~dp0"
cd /d "%ROOT%"

if not exist ".venv\Scripts\activate.bat" (
  echo [ERROR] No existe el entorno virtual .venv en esta carpeta.
  echo        Crea e instala dependencias primero.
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

echo ==========================================
echo  BOT - EJECUCION PERSONALIZADA (CUSTOM)
echo ==========================================
echo.

set "MODE=--train"
set /p MODE="Modo (--train / --real / vacio=auto) [--train]: "
if "%MODE%"=="" set "MODE=--train"

set "ACCOUNT=--demo"
set /p ACCOUNT="Cuenta (--demo / --live / vacio=auto) [--demo]: "
if "%ACCOUNT%"=="" set "ACCOUNT=--demo"

set "EXPL="
set /p EXPL="Explicacion (--explain / --no-explain / vacio=default) [default]: "

set "WARMUP=128"
set /p WARMUP="Warmup (entero) [128]: "
if "%WARMUP%"=="" set "WARMUP=128"

set "REPLAY_SAVE_EVERY=5"
set /p REPLAY_SAVE_EVERY="Replay-save-every (entero) [5]: "
if "%REPLAY_SAVE_EVERY%"=="" set "REPLAY_SAVE_EVERY=5"

set "RELEASE_EVERY=500"
set /p RELEASE_EVERY="Release-every (entero) [500]: "
if "%RELEASE_EVERY%"=="" set "RELEASE_EVERY=500"

set "NO_REPLAY_PERSIST="
set /p NO_REPLAY_PERSIST="No replay persist? (s/n) [n]: "
if /I "%NO_REPLAY_PERSIST%"=="s" set "NO_REPLAY_PERSIST=--no-replay-persist"
if /I "%NO_REPLAY_PERSIST%"=="si" set "NO_REPLAY_PERSIST=--no-replay-persist"
if /I "%NO_REPLAY_PERSIST%"=="n" set "NO_REPLAY_PERSIST="
if /I "%NO_REPLAY_PERSIST%"=="no" set "NO_REPLAY_PERSIST="

set "REPLAY_PATH=checkpoints\replay_buffer.pkl"
set /p REPLAY_PATH="Replay-path (ruta) [checkpoints\replay_buffer.pkl]: "
if "%REPLAY_PATH%"=="" set "REPLAY_PATH=checkpoints\replay_buffer.pkl"

echo.
echo [LOG] Guardando salida completa en:
echo       "%LOGFILE%"
echo.
echo [RUN] python -u main.py %MODE% %ACCOUNT% %EXPL% --warmup %WARMUP% --replay-save-every %REPLAY_SAVE_EVERY% --release-every %RELEASE_EVERY% --replay-path "%REPLAY_PATH%" %NO_REPLAY_PERSIST%
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "& { $OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); $env:PYTHONIOENCODING='utf-8'; $argsList = @('main.py'); if ($env:MODE -ne '') { $argsList += $env:MODE }; if ($env:ACCOUNT -ne '') { $argsList += $env:ACCOUNT }; if ($env:EXPL -ne '') { $argsList += $env:EXPL }; $argsList += @('--warmup', $env:WARMUP, '--replay-save-every', $env:REPLAY_SAVE_EVERY, '--release-every', $env:RELEASE_EVERY, '--replay-path', $env:REPLAY_PATH); if ($env:NO_REPLAY_PERSIST -ne '') { $argsList += $env:NO_REPLAY_PERSIST }; & python -u @argsList 2>&1 | Tee-Object -FilePath $env:LOGFILE; exit $LASTEXITCODE }"
set "EC=%ERRORLEVEL%"

echo.
echo [LOG] Archivo generado: "%LOGFILE%"
echo [EXIT] Codigo de salida: %EC%
pause
exit /b %EC%
