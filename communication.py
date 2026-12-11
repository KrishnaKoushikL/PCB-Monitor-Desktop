import os
import serial
from serial.tools import list_ports
def ports():
    p={x.device for x in list_ports.comports()}
    if os.name=="nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DEVICEMAP\SERIALCOMM") as k:
                for i in range(winreg.QueryInfoKey(k)[1]):
                    v=winreg.EnumValue(k,i)[1]
                    if isinstance(v,str) and v.startswith("COM"): p.add(v)
        except OSError: pass
    return sorted(p)
def connect(port,baud):
    return serial.Serial(port,baud,timeout=0,write_timeout=1)
