@echo off
set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\red_yellow_green.lnk"
if exist "%SHORTCUT%" (
    del "%SHORTCUT%"
    echo Autostart removed.
) else (
    echo No autostart shortcut found.
)
pause
