# PCB Monitor update — v1.2.0 candidate

## Install the changes only
1. Close the app. Back up source and the SQLite database (%LOCALAPPDATA%\PCB_Monitor\readings.db). If using Git, run git status and commit existing changes before replacing files. Pull remote README changes first only if the working tree is clean.
2. Extract this update ZIP into the existing source root, retaining the tests folder. Overwrite matching files. session.py and the new tests are additions. Do not delete main.py, requirements.txt, run_app.bat or existing Git history.
3. In Windows CMD (project root):
   ```cmd
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   python -m unittest discover -s tests -v
   python main.py
   ```
4. Close the app and run build_exe.bat or:
   ```cmd
   python -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name PCB_Monitor --distpath dist_onedir main.py
   ```
   This uses the directory build because the older onefile build had DLL extraction errors. Distribute the whole directory as a ZIP, including _internal.
   ```cmd
   powershell -NoProfile -Command "Compress-Archive -Path 'dist_onedir\PCB_Monitor' -DestinationPath 'PCB_Monitor_Windows_v1.2.0.zip' -Force"
   ```

## Test before hardware or release
### Simulator
Connect to Internal simulator. Select board 01 and Current; click GET: Received value = 12.34 A. Set target 15.50, click SET; simulator updates Current to 15.50, Voltage stays 48.00. Click GET, select Voltage: 48.00 V. Enter 52.50 and SET; Current stays 15.50. Attempt 700: rejected. Use simulator-only limits (e.g. current 0–20, voltage 40–55); values outside these limits are rejected. These examples are not real hardware limits.
### Virtual UART / Docklight
Connect PCB Monitor COM21; Docklight COM20, 9600 8N1 no flow control, HEX, big endian. Keep automatic repeat disabled for single tests. All frames below are 14 bytes.
| Test | Sequence | Expected |
|---|---|---|
| PUSH board 1 | 66 01 01 02 08 04 D2 12 C0 00 00 00 00 99 | 12.34, 48.00 |
| PUSH board 2 | 66 02 01 02 08 09 C4 13 88 00 00 00 00 99 | 25.00, 50.00 |
| Click GET board 1 | 66 01 02 02 08 00 00 00 00 00 00 00 00 99 | TX appears in Docklight |
| Simulate explicit GET reply | 66 01 02 02 08 04 D2 12 C0 00 00 00 00 99 | Received Current 12.34 or Voltage 48.00 |
| SET Current 15.50 preserving 48.00 | 66 01 03 02 08 06 0E 12 C0 00 00 00 00 99 | TX appears in Docklight; not marked applied |
| Simulate SET echo/reply | 66 01 03 02 08 06 0E 12 C0 00 00 00 00 99 | Unconfirmed; wait 3 s guard, then GET |
| Simulate GET readback | 66 01 02 02 08 06 0E 12 C0 00 00 00 00 99 | Readback matches requested pair |
| Bad length | 66 01 01 02 06 04 D2 12 C0 00 00 00 00 99 | Rejected, error counter |
| Silence | stop all transmissions | Board status waiting/no recent data; no stale readings shown |
For the simulated UART SET test ONLY, fill limits, confirm checkbox and send GET reply immediately before SET (default freshness 5 seconds). Example ranges 0–20 A and 40–55 V are only for this virtual test, NOT recommendations for a real PCB. Increase board silence timeout before connecting if manual testing needs more time.
GET has a 3-second response window: prepare Docklight reply before clicking GET. A queued late reply may be ambiguous; no automatic retries. Test one connected board sending repeatedly while the other is silent. Unplug simulated physical adapter on safe bench device or disconnect the port to distinguish serial failure from board silence.

### History & CSV
Every successful Connect starts a blank history. GET/SET TX and valid RX and system events are saved. Export after disconnect is possible until the next Connect. Inspect CSV Session ID and direction. Reconnect; new CSV must not include previous session rows. Existing legacy database history is preserved, not migrated into the new current connection. Each frame's HEX is separated into bytes; invalid raw chunks are labeled system events, not interpreted as valid frames. When opening CSV in Excel use text import for HEX columns if you need leading zeros.

### Physical hardware
Confirm UART voltage levels, framing, signedness, scale, writable setpoints, safe limits, firmware command format and replies with the hardware owner. Do not enable actual SET until verified on an appropriate safe test setup. The application does not change firmware, and cannot detect a PCB model absent an identification field. USB VID/PID describes the adapter, NOT the PCB. With no CRC/sequence ID, damaged payloads or delayed identical messages may be structurally valid. No production certification.

## Publish
In the existing Git repo after tests:
```cmd
git status
git diff
git add .gitignore dashboard.py protocol.py commands.py communication.py simulator.py storage.py session.py build_exe.bat README.md UPDATE_GUIDE.md tests/test_simulator.py tests/test_session.py tests/test_storage.py tests/test_dashboard.py
git diff --cached --stat
git commit -m "Add parameter controls and connection-scoped UART diagnostics"
git push origin main
```
The updated .gitignore excludes virtual environments, build directories, release ZIPs, local databases, and Python caches. If build artifacts were previously committed, ignoring them will not untrack them automatically; inspect the Git status before staging. Do not commit large binaries. Publish a new GitHub Release v1.2.0 only after validation; attach the Windows ZIP as a release asset. Do not overwrite old releases. Update download links to the actual asset name. 
