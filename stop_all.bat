@echo off
chcp 936 >nul

echo ========================================================
echo   Stopping WJX AutoFiller + ProxyPool + Redis
echo ========================================================
echo.

echo [1/4] Stopping WJX AutoFiller...
taskkill /F /IM WJX_AutoFiller.exe >nul 2>&1
if %errorlevel% equ 0 (
    echo       WJX_AutoFiller stopped.
) else (
    echo       WJX_AutoFiller not running.
)

echo [2/4] Stopping Chrome...
taskkill /F /IM chrome.exe >nul 2>&1
taskkill /F /IM chromedriver.exe >nul 2>&1
echo       Chrome stopped.

echo [3/4] Stopping ProxyPool (Python)...
taskkill /F /IM python.exe >nul 2>&1
if %errorlevel% equ 0 (
    echo       ProxyPool stopped.
) else (
    echo       ProxyPool not running.
)

echo [4/4] Stopping Redis...
taskkill /F /IM redis-server.exe >nul 2>&1
if %errorlevel% equ 0 (
    echo       Redis stopped.
) else (
    echo       Redis not running.
)

echo.
echo All services stopped.
echo.
pause
