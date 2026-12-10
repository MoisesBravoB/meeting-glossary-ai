@echo off
setlocal
cd /d "%~dp0"

set "APP_VERSION=%~1"
if "%APP_VERSION%"=="" set "APP_VERSION=1.0.0"

echo ==================================================
echo   Construyendo Instalador Meeting Glossary AI v%APP_VERSION%
echo ==================================================

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] No se encontro .venv. Crea el entorno virtual e instala requirements.txt.
    exit /b 1
)

set "ISCC="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if not defined ISCC (
    echo [ERROR] No se encontro Inno Setup 6 - ISCC.exe.
    echo Instalalo desde https://jrsoftware.org/isinfo.php
    exit /b 1
)

echo.
echo [1/3] Verificando PyInstaller...
.venv\Scripts\pip.exe install --quiet pyinstaller
if errorlevel 1 exit /b 1

echo [2/3] Compilando MeetingGlossaryAI.exe...
.venv\Scripts\pyinstaller.exe ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "MeetingGlossaryAI" ^
    --icon "assets\icon.ico" ^
    --add-data "assets;assets" ^
    main.py
if errorlevel 1 (
    echo [ERROR] Fallo la compilacion de MeetingGlossaryAI.exe.
    exit /b 1
)

echo [3/3] Generando instalador con Inno Setup...
"%ISCC%" /DAppVersion=%APP_VERSION% "installer\MeetingGlossaryAI.iss"
if errorlevel 1 (
    echo [ERROR] Fallo la generacion del instalador.
    exit /b 1
)

echo.
echo ==================================================
echo   LISTO!
echo   Instalador: %cd%\installer\output\MeetingGlossaryAI-Setup-%APP_VERSION%.exe
echo ==================================================
