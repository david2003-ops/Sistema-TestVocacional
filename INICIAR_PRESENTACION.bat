@echo off
setlocal
cd /d "%~dp0web"
echo ==========================================
echo  Sistema Test Vocacional - Modo Presentacion
echo ==========================================
where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js no encontrado en PATH.
  pause
  exit /b 1
)
if not exist "node_modules\.bin\next.cmd" (
  echo Instalando dependencias web por primera vez...
  call npm.cmd ci
  if errorlevel 1 (
    echo [ERROR] No se pudieron instalar dependencias web.
    pause
    exit /b 1
  )
)
echo.
echo Abre en tu navegador: http://localhost:3000
echo (Deja esta ventana abierta mientras usas la app)
echo.
call npm.cmd run dev
pause

