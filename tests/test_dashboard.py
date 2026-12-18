"""Optional GUI smoke test; run with Qt platform offscreen or on Windows."""
import os, tempfile, unittest, csv
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
try:
    from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
    import dashboard
except ImportError:
    QApplication=None
from protocol import encode
from storage import Storage

class FakeSerial:
    def __init__(self):
        self.is_open=True
        self.rx=b""
        self.writes=[]
    @property
    def in_waiting(self):
        if not self.is_open: raise OSError("unplugged")
        return len(self.rx)
    def read(self,n):
        data,self.rx=self.rx[:n],self.rx[n:]
        return data
    def write(self,data):
        self.writes.append(bytes(data))
        return len(data)
    def close(self): self.is_open=False

@unittest.skipIf(QApplication is None,"PySide6/pyserial not installed")
class GUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)
        with patch.object(dashboard,"Storage",lambda:Storage(self.path/"test.db")), patch.object(dashboard.communication,"ports",return_value=["COM21"]):
            self.w=dashboard.Window()
        self.w.timer.stop(); self.w.demo_timer.stop(); self.w.ui_timer.stop()
    def tearDown(self):
        self.w.close()
        self.temp.cleanup()
    def test_simulator_and_connection_csv(self):
        w=self.w
        self.assertEqual(w.table.rowCount(),0)
        w.start()
        old=w.session_id
        w.command(2)
        self.assertEqual(w.received.text(),"12.34 A")
        w.target.setText("15.50"); w.command(3)
        self.assertIn("Simulated SET applied",w.feedback.text())
        w.command(2)
        self.assertEqual(w.received.text(),"15.50 A")
        w.parameter.setCurrentIndex(1)
        self.assertEqual(w.received.text(),"48.00 V")
        w.target.setText("52.50"); w.command(3)
        w.command(2)
        self.assertEqual(w.received.text(),"52.50 V")
        rows=list(w.store.session_rows(old,-1,True))
        self.assertTrue(any(r["direction"]=="TX" and r["cmd"]=="03" for r in rows))
        w.stop(); w.start()
        self.assertNotEqual(w.session_id,old)
        dest=self.path/"export.csv"
        with patch.object(QFileDialog,"getSaveFileName",return_value=(str(dest),"CSV")):
            w.export()
        with dest.open(encoding="utf-8-sig",newline="") as f:
            records=list(csv.DictReader(f))
        self.assertTrue(records)
        self.assertTrue(all(r["Session ID"]==w.session_id for r in records))
        self.assertFalse(any(r["Direction"]=="TX" for r in records))
    def test_physical_fake_uart(self):
        w=self.w; conn=FakeSerial()
        w.modebox.setCurrentIndex(1)
        with patch.object(dashboard.communication,"connect",return_value=conn),patch.object(dashboard.communication,"describe_port",return_value="Test adapter"):
            w.start()
        self.assertFalse(w.setbtn.isEnabled())
        w.command(2)
        self.assertEqual(conn.writes[-1],bytes.fromhex("66 01 02 02 08 00 00 00 00 00 00 00 00 99"))
        conn.rx=encode(1,2,[1234,4800]); w.poll()
        self.assertEqual(w.received.text(),"12.34 A")
        w.approved.setChecked(True)
        for (lo,hi),(a,b) in zip(w.limits,[("0","20"),("40","55")]):
            lo.setText(a); hi.setText(b)
        w.target.setText("30"); w.command(3)
        self.assertEqual(len(conn.writes),1)
        w.target.setText("15.50")
        with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
            w.command(3)
        self.assertEqual(conn.writes[-1],encode(1,3,[1550,4800]))
        conn.rx=conn.writes[-1]; w.poll()
        self.assertIn("unverified",w.feedback.text())
        self.assertEqual(w.received.text(),"12.34 A")
        # Physical SET reply/echo cannot update measured value before GET/PUSH.
        w.state.block_until=0
        w.command(2); conn.rx=encode(1,2,[1550,4800]); w.poll()
        self.assertIn("matches",w.feedback.text())
        self.assertEqual(w.received.text(),"15.50 A")
        conn.close(); w.poll()
        self.assertEqual(w.mode,"offline")
