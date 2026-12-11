# PCB Monitor Desktop
Windows 10/11. Install Python 3.12 or 3.13 (64-bit) on the build laptop only.
Extract the ZIP, double-click build_exe.bat (internet required for dependencies).
Distribute dist/PCB_Monitor.exe. No VS Code or Python needed on recipient PCs.
Run run_app.bat for development. Tests: from project folder, `python -m unittest discover -s tests`.
Simulator: Connect, select board 01, SET 15.50 / 52.50 / 0 / 0, then GET. Subsequent PUSH retains values until application restart.
Virtual UART: select COM21, 9600, big endian, CRC off; open COM20 in Docklight (9600 8N1), send HEX 66 01 01 04 08 04 D2 12 C0 00 00 00 00 99. Expect 12.34 A, 48.00 V.
Physical UART: use compatible adapter and verified electrical levels, select correct COM port. Monitoring only: physical GET/SET intentionally disabled pending firmware confirmation.
Original protocol.py and commands.py retained unchanged. CRC is optional prototype CRC16; hardware compatibility unverified.
Database stored in %LOCALAPPDATA%/PCB_Monitor/readings.db. History includes simulator and physical readings; do not treat simulated readings as actual hardware measurements. CSV exports all stored rows.
Desktop version is local-only, with no web login or remote access. Simulator values reset on application restart. Windows GUI, serial hardware and EXE build require Windows validation.
