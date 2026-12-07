@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo  Instalando dependencias - Sistema Test Vocacional
echo ==========================================
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python no encontrado en PATH.
  pause
  exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js no encontrado en PATH.
  pause
  exit /b 1
)
if not exist .venv (
  echo [1/4] Creando entorno virtual Python...
  python -m venv .venv
)
echo [2/4] Instalando dependencias Python...
.\.venv\Scripts\python.exe -m pip install --upgrade pip >nul
.\.venv\Scripts\python.exe -m pip install -r python\requirements.txt
if errorlevel 1 (
  echo [ERROR] Fallo instalando dependencias Python.
  pause
  exit /b 1
)
echo [3/4] Instalando dependencias web (npm)...
cd web
call npm.cmd ci
if errorlevel 1 (
  echo [ERROR] Fallo instalando dependencias web.
  pause
  exit /b 1
)
cd ..
echo [4/4] (Opcional) Compilando Scala...
where sbt >nul 2>nul
if errorlevel 1 (
  echo [AVISO] sbt no encontrado en PATH. Instalalo para poder evaluar.
) else (
  cd scala
  call sbt compile
  cd ..
)
echo.
echo Listo. Ahora ejecuta INICIAR_PRESENTACION.bat
pause
