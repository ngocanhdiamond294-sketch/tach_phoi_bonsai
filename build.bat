@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"

if not exist "icon.ico" (
    echo [LOI] Khong tim thay icon.ico
    exit /b 1
)
if not exist "logo.png" (
    echo [LOI] Khong tim thay logo.png
    exit /b 1
)

"%PYTHON%" -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo [LOI] Khong tim thay Python hoac tkinter.
    exit /b 1
)

"%PYTHON%" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo Dang cai PyInstaller...
    "%PYTHON%" -m pip install pyinstaller
    if errorlevel 1 goto :error
)

"%PYTHON%" -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo Dang cai Pillow...
    "%PYTHON%" -m pip install pillow
    if errorlevel 1 goto :error
)

"%PYTHON%" -m PyInstaller --noconfirm --clean --noconsole --onefile ^
    --name "BonsaiStudio" ^
    --icon "icon.ico" ^
    --add-data "icon.ico;." ^
    --add-data "logo.png;." ^
    main.py
if errorlevel 1 goto :error

if not exist "dist\BonsaiStudio.exe" goto :error

echo.
echo Build thanh cong: dist\BonsaiStudio.exe
exit /b 0

:error
echo.
echo Build that bai.
exit /b 1
