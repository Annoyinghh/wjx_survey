@echo off
echo Building WJX AutoFiller Desktop App...
pip install pyinstaller flask requests beautifulsoup4 undetected-chromedriver selenium
pyinstaller build.spec
echo Build complete. Executable is in the dist/ folder.
pause
