@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name PCB_Monitor main.py || goto fail
echo Build complete: dist\PCB_Monitor.exe
pause
exit /b 0
:fail
echo Build failed. Install Python 3.12 or 3.13 and check the error above.
pause
exit /b 1
