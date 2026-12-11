import csv
from datetime import datetime
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QComboBox,QPushButton,QCheckBox,QLineEdit,QGroupBox,QPlainTextEdit,QTableWidget,QTableWidgetItem,QFileDialog,QMessageBox)
from protocol import Parser
from simulator import Simulator
from storage import Storage
import communication

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PCB Monitor & Control")
        self.resize(1100,780)
        self.conn=None; self.mode="offline"; self.parser=Parser(); self.sim=Simulator(); self.store=Storage()
        self.records=[]; self.cards={}
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root)
        title=QLabel("PCB Monitor & Control"); title.setStyleSheet("font-size:24px;font-weight:bold"); layout.addWidget(title)
        row=QHBoxLayout(); layout.addLayout(row)
        self.modebox=QComboBox(); self.modebox.addItems(["Internal simulator","Physical / virtual UART"])
        self.port=QComboBox(); self.port.setEditable(True)
        self.baud=QLineEdit("9600"); self.baud.setMaximumWidth(85)
        self.order=QComboBox(); self.order.addItems(["big","little"])
        self.crc=QCheckBox("CRC16")
        for label,w in [("Mode",self.modebox),("COM",self.port),("Baud",self.baud),("Byte order",self.order)]:
            row.addWidget(QLabel(label)); row.addWidget(w)
        row.addWidget(self.crc)
        self.button(row,"Refresh ports",self.refresh_ports)
        self.button(row,"Connect",self.start)
        self.button(row,"Disconnect",self.stop)
        self.status=QLabel("Offline"); layout.addWidget(self.status)
        grid=QGridLayout(); layout.addLayout(grid)
        for b in range(1,5):
            box=QGroupBox(f"Board {b:02}"); v=QVBoxLayout(box)
            label=QLabel("Current: — A   Voltage: — V\nParameters: —"); label.setStyleSheet("font-size:18px")
            v.addWidget(label); self.cards[b]=label; grid.addWidget(box,0,b-1)
        group=QGroupBox("Commands — simulator only"); row=QHBoxLayout(group); layout.addWidget(group)
        self.board=QComboBox(); self.board.addItems(["01","02","03","04"]); row.addWidget(self.board)
        self.getbtn=self.button(row,"GET",lambda:self.command(2))
        self.fields=[]
        for name,val in [("Current (A)","15.50"),("Voltage (V)","52.50"),("Param 3","0"),("Param 4","0")]:
            row.addWidget(QLabel(name)); field=QLineEdit(val); field.setMaximumWidth(85); row.addWidget(field); self.fields.append(field)
        self.setbtn=self.button(row,"SET",lambda:self.command(3))
        self.feedback=QLabel("Connect simulator to test commands."); layout.addWidget(self.feedback)
        row=QHBoxLayout(); layout.addLayout(row); row.addWidget(QLabel("TX / RX log"))
        self.format=QComboBox(); self.format.addItems(["HEX","Decimal","Binary"]); row.addWidget(self.format); self.format.currentTextChanged.connect(self.render_log)
        self.button(row,"Clear log",self.clear_log)
        self.logbox=QPlainTextEdit(); self.logbox.setReadOnly(True); self.logbox.setMaximumBlockCount(200); layout.addWidget(self.logbox,2)
        row=QHBoxLayout(); layout.addLayout(row); row.addWidget(QLabel("Saved history — latest 100"))
        self.button(row,"Refresh history",self.history); self.button(row,"Export CSV",self.export)
        self.table=QTableWidget(0,6); self.table.setHorizontalHeaderLabels(["Time","Board","CMD","Current","Voltage","HEX"]); self.table.horizontalHeader().setStretchLastSection(True); layout.addWidget(self.table,2)
        self.timer=QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(30)
        self.demo_timer=QTimer(self); self.demo_timer.timeout.connect(self.push); self.demo_timer.start(1000)
        self.refresh_ports(); self.history(); self.controls()
    def button(self,row,text,fn):
        b=QPushButton(text); b.clicked.connect(fn); row.addWidget(b); return b
    def refresh_ports(self):
        old=self.port.currentText(); self.port.clear(); self.port.addItems(communication.ports())
        if old: self.port.setCurrentText(old)
    def controls(self):
        for w in (self.modebox,self.port,self.baud,self.order,self.crc): w.setEnabled(self.mode=="offline")
        self.getbtn.setEnabled(self.mode=="demo"); self.setbtn.setEnabled(self.mode=="demo")
    def start(self):
        self.stop()
        try:
            self.parser=Parser(self.order.currentText(),self.crc.isChecked())
            if self.modebox.currentIndex()==0: self.mode="demo"
            else:
                self.conn=communication.connect(self.port.currentText(),int(self.baud.text())); self.mode="serial"
            self.status.setText("Connected: "+self.mode+" "+(self.port.currentText() if self.conn else ""))
            self.controls()
            if self.mode=="demo": self.push()
        except Exception as e: self.stop(); self.status.setText(str(e))
    def stop(self):
        if self.conn:
            try: self.conn.close()
            except Exception: pass
        self.conn=None; self.mode="offline"; self.status.setText("Offline — readings may be stale"); self.controls()
        for label in self.cards.values(): label.setText("Current: — A   Voltage: — V\nParameters: —")
    def log(self,direction,data):
        self.records.append((datetime.now().strftime("%H:%M:%S"),direction,bytes(data))); self.records=self.records[-200:]; self.render_log()
    def render_log(self,*args):
        fmt=self.format.currentText()
        def convert(data):
            return data.hex(" ").upper() if fmt=="HEX" else " ".join(str(x) if fmt=="Decimal" else f"{x:08b}" for x in data)
        self.logbox.setPlainText("\n".join(f"{t} {d} {convert(data)}" for t,d,data in self.records)); self.logbox.verticalScrollBar().setValue(self.logbox.verticalScrollBar().maximum())
    def clear_log(self):
        self.records.clear(); self.render_log()
    def receive(self,data):
        self.log("RX",data)
        for f in self.parser.feed(data):
            f["time"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.store.add(f)
            if len(f["raw"])>=2:
                self.cards[f["board"]].setText(f'Current: {f["current"]} A   Voltage: {f["voltage"]} V\nParameters: {f["raw"][2:]}')
    def poll(self):
        if self.conn:
            try:
                n=self.conn.in_waiting
                if n: self.receive(self.conn.read(min(n,4096)))
            except Exception as e: self.stop(); self.status.setText("UART error: "+str(e))
    def push(self):
        if self.mode=="demo":
            try:
                for b in range(1,5): self.receive(self.sim.push(b,self.parser.order,self.parser.crc))
            except Exception as e: self.stop(); self.status.setText(str(e))
    def command(self,cmd):
        if self.mode!="demo": return
        try:
            tx,rx=self.sim.command(int(self.board.currentText()),cmd,[f.text() for f in self.fields],self.parser.order,self.parser.crc)
            self.log("TX",tx); self.receive(rx); self.feedback.setText(("GET" if cmd==2 else "SET")+" successful — simulated response received"); self.history()
        except Exception as e: self.feedback.setText("Command failed: "+str(e))
    def history(self):
        rows=self.store.history(); self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,v in enumerate(row): self.table.setItem(i,j,QTableWidgetItem(str(v)))
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,"Export history","readings.csv","CSV (*.csv)")
        if path:
            try:
                with open(path,"w",newline="",encoding="utf-8") as f:
                    w=csv.writer(f); w.writerow(["time","board","cmd","current","voltage","hex"]); w.writerows(self.store.history(-1))
                self.feedback.setText("CSV exported")
            except Exception as e: QMessageBox.warning(self,"Export failed",str(e))
    def closeEvent(self,event):
        self.timer.stop(); self.demo_timer.stop(); self.stop(); self.store.db.close(); event.accept()
