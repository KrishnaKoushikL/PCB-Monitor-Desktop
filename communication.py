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

def describe_port(port):
    """USB adapter identity, not downstream PCB identity."""
    for info in list_ports.comports():
        if info.device.upper()==port.upper():
            description = info.description or port
            if info.vid is not None and info.pid is not None:
                description += f" | USB {info.vid:04X}:{info.pid:04X}"
            return description
    return f"{port} | adapter identity unavailable"

def transmit(conn, data):
    if conn is None or not conn.is_open:
        raise IOError("UART port is not open")
    if conn.write(data) != len(data):
        raise IOError("Incomplete UART write; device execution unknown")
