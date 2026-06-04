@echo off
echo === Testing port detection ===
echo.
echo --- Check Redis 6379 ---
netstat -an | find "LISTENING" | find ":6379" >nul 2>&1
if %errorlevel% neq 0 (
    echo Redis NOT detected
) else (
    echo Redis detected OK
)

echo --- Check ProxyPool 5555 ---
netstat -an | find "LISTENING" | find ":5555" >nul 2>&1
if %errorlevel% neq 0 (
    echo ProxyPool NOT detected
) else (
    echo ProxyPool detected OK
)

echo.
pause
