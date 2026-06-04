import os

bat_content = """@echo off
chcp 936 >nul

echo ========================================================
echo   WJX AutoFiller + ProxyPool
echo ========================================================
echo.

echo [1/3] Starting Redis...
cd /d "%~dp0Redis"
start "Redis Server" redis-server.exe redis.windows.conf
timeout /t 2 >nul

echo [2/3] Starting ProxyPool...
cd /d "%~dp0ProxyPool"
start "ProxyPool" python run.py
timeout /t 3 >nul

echo [3/3] Starting WJX AutoFiller (Python)...
cd /d "%~dp0wjx_survey"
start "WJX AutoFiller" python app.py

echo.
echo All services started!
echo ProxyPool API: http://localhost:5555
echo WJX AutoFiller: http://localhost:5002
echo Redis port: 6379
echo.
pause
"""

bat_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'start_all.bat')
with open(bat_path, 'w', encoding='ansi') as f:
    f.write(bat_content)
print(f"Written to {bat_path}")
