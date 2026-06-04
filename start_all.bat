@echo off
chcp 936 >nul

echo ========================================================
echo   WJX AutoFiller + ProxyPool
echo ========================================================
echo.

echo [1/3] Starting Redis...
cd /d "%~dp0Redis"
start "Redis Server" redis-server.exe redis.windows.conf

:: Wait for Redis (port 6379)
echo       Waiting for Redis...
set WAIT=0
:wait_redis
netstat -an | find "LISTENING" | find ":6379" >nul 2>&1
if %errorlevel% neq 0 (
    set /a WAIT+=1
    if %WAIT% geq 15 (
        echo [ERROR] Redis failed to start! Aborting.
        pause
        exit /b 1
    )
    timeout /t 1 >nul
    goto wait_redis
)
echo       Redis is ready. (took %WAIT%s)

echo [2/3] Starting ProxyPool...
cd /d "%~dp0ProxyPool"
start "ProxyPool" cmd /k "E:\anaconda3\python.exe run.py || (echo. & echo [ERROR] ProxyPool crashed! & pause)"

:: Wait for ProxyPool (port 5555)
echo       Waiting for ProxyPool...
set WAIT=0
:wait_proxy
netstat -an | find "LISTENING" | find ":5555" >nul 2>&1
if %errorlevel% neq 0 (
    set /a WAIT+=1
    if %WAIT% geq 30 (
        echo [WARN] ProxyPool failed to start. AutoFiller will use direct IP.
        goto start_filler
    )
    timeout /t 1 >nul
    goto wait_proxy
)
echo       ProxyPool is ready. (took %WAIT%s)

:start_filler
echo [3/3] Starting WJX AutoFiller...
cd /d "%~dp0wjx_survey"
start "WJX AutoFiller" dist\WJX_AutoFiller.exe

echo.
echo All services started!
echo ProxyPool API: http://localhost:5555
echo WJX AutoFiller: http://localhost:5002
echo Redis port: 6379
echo.
pause
