@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name PCB_Monitor --distpath dist_onedir main.py || goto fail
echo Build complete: dist_onedir\PCB_Monitor\PCB_Monitor.exe
echo Share the complete folder as a ZIP, including _internal.
pause
exit /b 0
:fail
echo Build failed. Check the error above.
pause
exit /b 1
