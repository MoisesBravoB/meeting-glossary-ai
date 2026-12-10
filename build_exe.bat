@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Construyendo MeetingGlossaryAI.exe + Acceso directo
echo ==================================================

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] No se encontro .venv. Ejecuta primero run.bat o crea el entorno virtual.
    pause
    exit /b 1
)

echo.
echo [1/3] Instalando/verificando PyInstaller...
.venv\Scripts\pip.exe install --quiet pyinstaller
if errorlevel 1 (
    echo [ERROR] No se pudo instalar PyInstaller.
    pause
    exit /b 1
)

echo [2/3] Compilando ejecutable con icono propio...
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
    pause
    exit /b 1
)

if exist "config.json" (
    copy /Y "config.json" "dist\config.json" >nul
)

echo [3/3] Creando acceso directo en el Escritorio...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$WshShell = New-Object -ComObject WScript.Shell; " ^
    "$Desktop = [Environment]::GetFolderPath('Desktop'); " ^
    "$Shortcut = $WshShell.CreateShortcut((Join-Path $Desktop 'Meeting Glossary AI.lnk')); " ^
    "$Shortcut.TargetPath = (Resolve-Path 'dist\MeetingGlossaryAI.exe').Path; " ^
    "$Shortcut.WorkingDirectory = (Resolve-Path 'dist').Path; " ^
    "$Shortcut.IconLocation = (Resolve-Path 'assets\icon.ico').Path; " ^
    "$Shortcut.Description = 'Asistente IA de terminos tecnicos en tiempo real'; " ^
    "$Shortcut.Save()"

echo.
echo ==================================================
echo   LISTO!
echo   Ejecutable: %cd%\dist\MeetingGlossaryAI.exe
echo   Acceso directo creado en tu Escritorio: Meeting Glossary AI
echo ==================================================
pause
