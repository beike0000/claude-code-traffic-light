@echo off
REM Build standalone .exe with PyInstaller
REM Creates dist/RYG_Status/ folder with the app and assets

cd /d "%~dp0"

REM Build with onedir (assets stay next to .exe)
pyinstaller ^
  --noconsole ^
  --onedir ^
  --name RYG_Status ^
  --add-data "assets;assets" ^
  --hidden-import light_renderer ^
  --hidden-import hook_writer ^
  --hidden-import pystray ^
  --hidden-import pystray._win32 ^
  floating_window.pyw

REM Copy companion files next to the .exe
copy /Y hook_writer.py dist\RYG_Status\ >nul
copy /Y install_hooks.py dist\RYG_Status\ >nul
copy /Y launch.bat dist\RYG_Status\ >nul
copy /Y README.md dist\RYG_Status\ >nul

echo.
echo Build complete: dist\RYG_Status\RYG_Status.exe
echo To distribute, zip the dist\RYG_Status\ folder.
pause
