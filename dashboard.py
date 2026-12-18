import csv
from datetime import datetime
from time import monotonic
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QComboBox,QPushButton,QCheckBox,QLineEdit,QGroupBox,QPlainTextEdit,QTableWidget,QTableWidgetItem,QFileDialog,QMessageBox,QSpinBox,QAbstractItemView,QTabWidget,QSplitter,QScrollArea)
from protocol import Parser
from commands import request, approved_limits, selected_set, engineering_pair, PARAMETERS
from simulator import Simulator
from storage import Storage, COLUMNS, event_row
from session import ConnectionState
import communication

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PCB Monitor & Control")
        self.resize(1280,850)
        self.setWindowState(self.windowState() | Qt.WindowState.WindowMaximized)
        self.conn=None; self.mode="offline"; self.parser=Parser(); self.sim=Simulator(); self.store=Storage()
        self.records=[]; self.cards={}
        self.session_id=None; self.state=ConnectionState(); self.source=""; self.adapter=""
        self.storage_ok=True; self.last_chunk=None; self.board_health={}; self.history_dirty=False
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root); layout.setSpacing(5)
        title=QLabel("PCB Monitor & Control"); title.setStyleSheet("font-size:24px;font-weight:bold")
        title_row=QHBoxLayout(); layout.addLayout(title_row); title_row.addWidget(title); title_row.addStretch()
        self.expandbtn=QPushButton("Expand logs"); self.expandbtn.setCheckable(True)
        self.expandbtn.setToolTip("Give the communication log or connection history the full available window height.")
        title_row.addWidget(self.expandbtn)
        row=QHBoxLayout(); layout.addLayout(row)
        self.modebox=QComboBox(); self.modebox.addItems(["Internal simulator","Physical / virtual UART"])
        self.port=QComboBox(); self.port.setEditable(True)
        self.baud=QLineEdit("9600"); self.baud.setMaximumWidth(85)
        self.order=QComboBox(); self.order.addItems(["big","little"])
        self.crc=QCheckBox("CRC16 (future)"); self.crc.setVisible(False)
        for label,w in [("Mode",self.modebox),("COM",self.port),("Baud",self.baud),("Byte order",self.order)]:
            row.addWidget(QLabel(label)); row.addWidget(w)
        self.refreshbtn=self.button(row,"Refresh ports",self.refresh_ports)
        self.connectbtn=self.button(row,"Connect",self.start)
        self.disconnectbtn=self.button(row,"Disconnect",self.stop)
        self.status=QLabel("Offline"); layout.addWidget(self.status)
        # Keep connection controls visible; the upper monitor is scrollable and resizable.
        self.splitter=QSplitter(Qt.Orientation.Vertical)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(8)
        self.splitter.setStyleSheet("QSplitter::handle:vertical { background: palette(mid); }")
        layout.addWidget(self.splitter,1)
        self.monitor_scroll=QScrollArea(); self.monitor_scroll.setWidgetResizable(True)
        self.monitor_scroll.setMinimumHeight(120)
        monitor=QWidget(); monitor_layout=QVBoxLayout(monitor)
        monitor_layout.setContentsMargins(3,3,3,3); monitor_layout.setSpacing(4)
        self.monitor_scroll.setWidget(monitor); self.splitter.addWidget(self.monitor_scroll)
        row=QHBoxLayout(); monitor_layout.addLayout(row)
        self.stale=QSpinBox(); self.stale.setRange(1,300); self.stale.setValue(5); self.stale.setSuffix(" s")
        row.addWidget(QLabel("Board silence timeout")); row.addWidget(self.stale)
        self.pushget=QCheckBox("Show PUSH received after GET (unconfirmed reply)")
        row.addWidget(self.pushget); row.addStretch()
        self.health=QLabel("No connection"); self.health.setWordWrap(True); monitor_layout.addWidget(self.health)
        self.identity=QLabel("No device detected"); self.identity.setWordWrap(True); monitor_layout.addWidget(self.identity)
        panels=QHBoxLayout(); monitor_layout.addLayout(panels)
        boards=QWidget(); grid=QGridLayout(boards); grid.setContentsMargins(0,0,0,0)
        panels.addWidget(boards,1)
        self.board_status={}
        for b in range(1,3):
            box=QGroupBox(f"Board {b:02}"); v=QVBoxLayout(box)
            label=QLabel("Current: — A\nVoltage: — V"); label.setStyleSheet("font-size:20px")
            status=QLabel("Offline")
            v.addWidget(label); v.addWidget(status); self.cards[b]=label; self.board_status[b]=status
            grid.addWidget(box,0,b-1,Qt.AlignmentFlag.AlignTop)
        # Retain existing command area; separate the received value from the editable target.
        group=QGroupBox("Commands — simulator / UART"); panels.addWidget(group,2)
        g=QGridLayout(group)
        self.board=QComboBox(); self.board.addItems(["01","02"])
        self.parameter=QComboBox(); self.parameter.addItems(list(PARAMETERS))
        self.received=QLineEdit(); self.received.setReadOnly(True); self.received.setPlaceholderText("No valid reading")
        self.target=QLineEdit(); self.target.setPlaceholderText("New selected value")
        for col,(label,w) in enumerate([("Board",self.board),("Parameter",self.parameter),("Received value",self.received),("SET value",self.target)]):
            g.addWidget(QLabel(label),0,col); g.addWidget(w,1,col)
        self.getbtn=QPushButton("GET"); self.getbtn.clicked.connect(lambda:self.command(2)); g.addWidget(self.getbtn,1,4)
        self.setbtn=QPushButton("SET"); self.setbtn.clicked.connect(lambda:self.command(3)); g.addWidget(self.setbtn,1,5)
        self.limits=[]
        for i,label in enumerate(("Current (A)","Voltage (V)")):
            low=QLineEdit(); high=QLineEdit(); low.setPlaceholderText("Min"); high.setPlaceholderText("Max")
            self.limits.append((low,high))
            g.addWidget(QLabel(label+" allowed min / max"),2+i,0,1,2)
            g.addWidget(low,2+i,2); g.addWidget(high,2+i,3)
        self.approved=QCheckBox("Physical SET: both fields confirmed writable; limits approved")
        self.approved.setToolTip("Confirm with PCB firmware documentation that both fields are writable setpoints and limits are approved. GET must return both writable setpoints. SET always sends a pair, preserving the other from a fresh explicit GET.")
        g.addWidget(self.approved,4,0,1,6)
        self.command_hint=QLabel("GET requests both fields; SET preserves the other value from a fresh GET.")
        self.command_hint.setWordWrap(True); grid.addWidget(self.command_hint,1,0,1,2)
        self.feedback=QLabel("Connect simulator or UART to send commands."); self.feedback.setWordWrap(True); grid.addWidget(self.feedback,2,0,1,2); grid.setRowStretch(3,1); monitor_layout.addStretch()
        self.board.currentIndexChanged.connect(self.selection_changed)
        self.parameter.currentIndexChanged.connect(self.selection_changed)
        self.approved.toggled.connect(self.controls)
        self.tabs=QTabWidget(); self.splitter.addWidget(self.tabs)
        self.tabs.setMinimumHeight(230)
        self.tabs.setStyleSheet("QTabBar::tab { font-size: 13px; padding: 9px 20px; }")
        log_area=QWidget(); log_layout=QVBoxLayout(log_area)
        self.tabs.addTab(log_area,"Communication log")
        row=QHBoxLayout(); log_layout.addLayout(row); row.addWidget(QLabel("TX / RX format"))
        self.format=QComboBox(); self.format.addItems(["HEX","Decimal","Binary"]); row.addWidget(self.format); self.format.currentTextChanged.connect(self.render_log)
        self.button(row,"Clear log",self.clear_log); row.addStretch()
        self.logbox=QPlainTextEdit(); self.logbox.setReadOnly(True); self.logbox.setMaximumBlockCount(200)
        mono=QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont); mono.setPointSize(11)
        self.logbox.setFont(mono)
        self.logbox.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        log_layout.addWidget(self.logbox,1)
        history_area=QWidget(); history_layout=QVBoxLayout(history_area)
        self.tabs.addTab(history_area,"Connection history")
        row=QHBoxLayout(); history_layout.addLayout(row); row.addWidget(QLabel("Current session — latest 100"))
        self.button(row,"Refresh history",self.history); self.button(row,"Export CSV",self.export); row.addStretch()
        self.table=QTableWidget(0,len(COLUMNS)); self.table.setHorizontalHeaderLabels(list(COLUMNS))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table_font=self.table.font(); table_font.setPointSize(11); self.table.setFont(table_font)
        self.table.horizontalHeader().setFont(table_font)
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.horizontalHeader().setMinimumSectionSize(45)
        self.table.setWordWrap(False)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for index,width in enumerate((220,90,70,65,125,95,95,320,170,190)):
            self.table.setColumnWidth(index,width)
        for index in range(10,len(COLUMNS)-1): self.table.setColumnWidth(index,120 if index>=15 else 85)
        self.table.setColumnWidth(len(COLUMNS)-1,465)
        history_layout.addWidget(self.table,1)
        self.splitter.setStretchFactor(0,1); self.splitter.setStretchFactor(1,2)
        self.splitter.setSizes([380,420])
        self.monitor_sizes=[380,420]
        self.splitter.handle(1).setToolTip("Drag up to enlarge the logs, or down to enlarge the dashboard.")
        self.expandbtn.toggled.connect(self.toggle_log_expansion)
        self.timer=QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(30)
        self.demo_timer=QTimer(self); self.demo_timer.timeout.connect(self.push); self.demo_timer.start(1000)
        self.ui_timer=QTimer(self); self.ui_timer.timeout.connect(self.refresh_ui); self.ui_timer.start(250)
        self.refresh_ports(); self.history(); self.controls()

    def toggle_log_expansion(self,expanded):
        if expanded:
            self.monitor_sizes=self.splitter.sizes()
            self.monitor_scroll.hide()
            self.expandbtn.setText("Restore dashboard")
        else:
            self.monitor_scroll.show()
            self.splitter.setSizes(self.monitor_sizes)
            self.expandbtn.setText("Expand logs")

    def button(self,row,text,fn):
        b=QPushButton(text); b.clicked.connect(fn); row.addWidget(b); return b

    def refresh_ports(self):
        old=self.port.currentText(); self.port.clear()
        try: self.port.addItems(communication.ports())
        except Exception as e: self.status.setText("Port discovery error: "+str(e))
        if old: self.port.setCurrentText(old)

    def controls(self,*args):
        offline=self.mode=="offline"
        busy=self.state.pending is not None or monotonic()<self.state.block_until
        for w in (self.modebox,self.port,self.baud,self.order,self.stale,self.pushget,self.refreshbtn,self.connectbtn):
            w.setEnabled(offline)
        self.disconnectbtn.setEnabled(not offline)
        self.getbtn.setEnabled(not offline and not busy)
        # Keep SET accessible for feedback after enabling the physical safety gate.
        self.setbtn.setEnabled(not offline and not busy and self.storage_ok and
                               (self.mode=="demo" or self.approved.isChecked()))
        self.approved.setEnabled(self.mode=="serial" and not busy)
        for w in (self.board,self.parameter,self.target,*(x for pair in self.limits for x in pair)):
            w.setEnabled(not busy)

    def selection_changed(self,*args):
        self.target.clear()
        self.update_selected()

    def start(self):
        if self.mode!="offline": return
        try:
            order=self.order.currentText()
            if self.modebox.currentIndex()==0:
                self.mode="demo"; self.sim=Simulator()
                self.source="Simulator"; self.adapter="Built-in simulator"
            else:
                port=self.port.currentText().strip()
                if not port: raise ValueError("Select a COM port.")
                baud=int(self.baud.text())
                if baud<=0: raise ValueError("Baud rate must be positive.")
                self.conn=communication.connect(port,baud); self.mode="serial"
                self.source=port+" @ "+str(baud)
                try: self.adapter=communication.describe_port(port)
                except Exception: self.adapter=port+" | adapter identity unavailable"
            self.parser=Parser(order,False)
            self.state=ConnectionState(self.stale.value())
            self.session_id=self.store.new_session()
            self.storage_ok=True; self.last_chunk=None; self.board_health={}; self.started=monotonic()
            self.clear_log(); self.table.setRowCount(0); self.received.clear(); self.target.clear()
            self.approved.setChecked(False)
            for low,high in self.limits:
                low.setText("0.00" if self.mode=="demo" else "")
                high.setText("655.35" if self.mode=="demo" else "")
            self.status.setText("Connected: "+self.source)
            self.feedback.setText("Simulator limits are encoding limits only." if self.mode=="demo" else
                                  "GET is available; physical SET requires approved limits and fresh explicit GET.")
            self.system("Connected — new connection session")
            self.controls(); self.refresh_ui()
            if self.mode=="demo": self.push()
        except Exception as e:
            self.stop(); self.status.setText("Connection failed: "+str(e))

    def stop(self):
        if self.mode!="offline":
            if self.state.pending: self.system("Disconnected with command pending — execution unverified", self.state.pending.board)
            self.system("Disconnected")
        if self.conn:
            try: self.conn.close()
            except Exception: pass
        self.conn=None; self.mode="offline"; self.state=ConnectionState()
        self.status.setText("Offline"); self.health.setText("Disconnected")
        self.identity.setText("No active device")
        self.approved.setChecked(False); self.received.clear()
        for b,label in self.cards.items():
            label.setText("Current: — A\nVoltage: — V"); self.board_status[b].setText("Offline")
        self.controls(); self.history()

    def log(self,direction,data,note=""):
        self.records.append((datetime.now().strftime("%H:%M:%S.%f")[:-3],direction,bytes(data),note))
        self.records=self.records[-200:]; self.render_log()

    def render_log(self,*args):
        fmt=self.format.currentText()
        def convert(data):
            return data.hex(" ").upper() if fmt=="HEX" else " ".join(str(x) if fmt=="Decimal" else f"{x:08b}" for x in data)
        self.logbox.setPlainText("\n".join(f"{t} {d} {convert(data)}"+(f" | {note}" if note else "") for t,d,data,note in self.records))
        self.logbox.verticalScrollBar().setValue(self.logbox.verticalScrollBar().maximum())

    def clear_log(self):
        self.records.clear(); self.render_log()

    def make_event(self,direction,status,data=b"",frame=None,parameter="",board=None):
        f=frame or {}
        return dict(time=datetime.now().isoformat(sep=" ",timespec="milliseconds"),direction=direction,
                    board=f'{f.get("board",board):02d}' if f.get("board",board) is not None else "",
                    cmd=f'{f["cmd"]:02X}' if "cmd" in f else "",
                    parameter=parameter,current=f.get("current",""),voltage=f.get("voltage",""),
                    status=status,source=self.source,adapter=self.adapter,
                    hex=data.hex(" ").upper(),frame=int(frame is not None))

    def save_events(self,events):
        if not events or not self.session_id: return
        try:
            self.store.add_events(self.session_id,events); self.history_dirty=True
        except Exception as e:
            self.storage_ok=False
            self.feedback.setText("History write failed; some records may be missing. SET disabled: "+str(e))
            self.log("SYS",b"","History write failed: "+str(e))

    def system(self,message,board=None,data=b""):
        self.log("SYS",data,message); self.save_events([self.make_event("SYS",message,data,board=board)])

    def receive(self,data):
        if not data: return
        self.last_chunk=monotonic()
        self.log("RX",data)
        before=(self.parser.invalid,self.parser.discarded)
        frames=self.parser.feed(data)
        events=[]
        if before!=(self.parser.invalid,self.parser.discarded):
            note=f"Frame validation: {self.parser.invalid-before[0]} invalid header/end, {self.parser.discarded-before[1]} discarded bytes"
            self.log("SYS",b"",note)
            events.append(self.make_event("SYS",note,data))
        for f in frames:
            result,p=self.state.accept(f,simulated=self.mode=="demo",allow_push_get=self.pushget.isChecked())
            param=PARAMETERS[p.parameter] if p else ""
            events.append(self.make_event("RX",result,bytes.fromhex(f["hex"]),f,param))
            if p:
                if p.cmd==2:
                    self.update_selected()
                    self.feedback.setText(f"Board {p.board:02}: {result} — {param}: {self.received.text()}")
                else:
                    self.feedback.setText(f"Board {p.board:02}: {result}")
                self.log("SYS",b"",result)
        self.save_events(events)
        if frames: self.update_selected()
        self.controls()

    def update_selected(self):
        board=int(self.board.currentText())
        raw=self.state.readings.get(board)
        if self.mode!="offline" and raw is not None and self.state.fresh(board):
            i=self.parameter.currentIndex()
            self.received.setText(f"{raw[i]/100:.2f} {'A' if i==0 else 'V'}")
        else:
            self.received.clear()

    def check_timeout(self):
        p=self.state.expire()
        if p:
            msg=f"Board {p.board:02}: {'GET' if p.cmd==2 else 'SET'} response timeout — not confirmed"
            self.feedback.setText(msg); self.system(msg,p.board)
        if self.parser.buffer and self.last_chunk is not None and monotonic()-self.last_chunk>=2:
            data=bytes(self.parser.buffer)
            self.parser.discard_partial()
            self.system("Incomplete frame timed out; bytes discarded",data=data)

    def poll(self):
        if self.mode=="offline": return
        self.check_timeout()
        if self.conn:
            try:
                if not self.conn.is_open: raise IOError("Serial port closed")
                n=self.conn.in_waiting
                data=self.conn.read(min(n,4096)) if n else b""
            except Exception as e:
                self.system("UART read/connection failure: "+str(e)); self.stop()
                self.status.setText("UART disconnected/error: "+str(e)); return
            if data:
                try: self.receive(data)
                except Exception as e:
                    self.system("Data processing error: "+str(e))
                    self.feedback.setText("Processing error: "+str(e))

    def push(self):
        if self.mode=="demo":
            try:
                for b in range(1,3): self.receive(self.sim.push(b,self.parser.order,self.parser.crc))
            except Exception as e:
                self.system("Simulator error: "+str(e)); self.stop(); self.status.setText(str(e))

    def command(self,cmd):
        if self.mode=="offline": return
        self.check_timeout()
        attempted=None
        try:
            if self.state.pending or monotonic()<self.state.block_until: raise ValueError("Wait for the previous command.")
            board=int(self.board.currentText()); param=self.parameter.currentIndex()
            pair=None
            if cmd==3:
                if not self.storage_ok: raise ValueError("History storage failed. SET locked.")
                if self.mode=="serial" and not self.approved.isChecked(): raise ValueError("Confirm physical SET firmware and approved ranges first.")
                limits=approved_limits([(lo.text(),hi.text()) for lo,hi in self.limits])
                pair=selected_set(self.state.get_pair(board),param,self.target.text(),limits)
                if self.mode=="serial":
                    prompt=(f"Board {board:02}: send both fields?\nCurrent: {pair[0]/100:.2f} A\nVoltage: {pair[1]/100:.2f} V\n"
                            "Only proceed if both are verified writable setpoints on approved test hardware. Transmission is not execution confirmation.")
                    if QMessageBox.question(self,"Physical SET",prompt,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                                            QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
                    # Modal confirmation may outlast freshness or connection.
                    if self.mode!="serial": raise ValueError("Connection changed.")
                    if pair!=selected_set(self.state.get_pair(board),param,self.target.text(),limits):
                        raise ValueError("Readback changed. GET again.")
            values=engineering_pair(pair) if pair is not None else []
            tx=request(board,cmd,values,self.parser.order,self.parser.crc)
            attempted=tx
            f=Parser(self.parser.order,self.parser.crc).feed(tx)[0]
            if cmd==2: f["current"]=f["voltage"]="" # request zeros are not measurements
            if self.mode=="serial":
                communication.transmit(self.conn,tx)
                rx=None
            else:
                _,rx=self.sim.command(board,cmd,values,self.parser.order,self.parser.crc)
            name="GET" if cmd==2 else "SET"
            self.state.begin(board,cmd,param,tx,pair)
            self.log("TX",tx,f"{name} {PARAMETERS[param]} — Board {board:02}")
            self.save_events([self.make_event("TX",name+" transmitted; waiting for reply",tx,f,PARAMETERS[param])])
            self.feedback.setText(name+" transmitted — waiting for response")
            self.controls()
            if rx is not None: self.receive(rx)
            self.history()
        except Exception as e:
            self.feedback.setText("Command failed: "+str(e))
            if attempted is not None:
                self.state.verified_get.pop(board,None)
                self.state.pending=None
                self.state.block_until=monotonic()+self.state.response_seconds
                self.system("Command transmission/processing failed; execution unknown: "+str(e),board,attempted)
            else:
                self.log("SYS",b"","Command blocked: "+str(e))
            self.controls()

    def refresh_ui(self):
        if self.mode!="offline":
            self.check_timeout()
            detected=[]
            for b,label in self.cards.items():
                fresh=self.state.fresh(b)
                raw=self.state.readings.get(b)
                if b in self.state.last_seen: detected.append(f"{b:02}")
                if fresh and raw is not None:
                    label.setText(f"Current: {raw[0]/100:.2f} A\nVoltage: {raw[1]/100:.2f} V")
                    status=f"Online | last valid reading {monotonic()-self.state.last_seen[b]:.1f} s ago"
                    health="online"
                else:
                    label.setText("Current: — A\nVoltage: — V")
                    health="lost" if b in self.state.last_seen or monotonic()-self.started>=self.stale.value() else "waiting"
                    status="No recent valid data" if health=="lost" else "Waiting for first frame"
                self.board_status[b].setText(status)
                previous=self.board_health.get(b)
                if health!=previous:
                    self.board_health[b]=health
                    if health!="waiting": self.system(f"Board {b:02}: {health}",b)
            self.identity.setText("Adapter: "+self.adapter+" | Seen board IDs: "+(", ".join(detected) or "none")+
                                  " | Protocol: 14-byte (02/08) | PCB model: "+("simulated" if self.mode=="demo" else "not reported by protocol"))
            quality=f"Invalid headers/ends: {self.parser.invalid} | Discarded bytes: {self.parser.discarded}"
            self.health.setText(quality+(" | History storage error" if not self.storage_ok else ""))
            self.update_selected(); self.controls()
        if self.history_dirty: self.history()

    def history(self):
        try:
            rows=list(self.store.session_rows(self.session_id))
            self.table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for j,v in enumerate(event_row(row)):
                    self.table.setItem(i,j,QTableWidgetItem("" if v is None else str(v)))
            self.history_dirty=False
        except Exception as e:
            self.storage_ok=False; self.history_dirty=False
            self.feedback.setText("History read failed: "+str(e))

    def export(self):
        if not self.session_id:
            QMessageBox.information(self,"Export history","Connect first to create a session.")
            return
        if not self.storage_ok and QMessageBox.question(self,"Partial history","Some records may be missing. Export available records?",
                                                         QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        session_id=self.session_id
        path,_=QFileDialog.getSaveFileName(self,"Export current connection","readings.csv","CSV (*.csv)")
        if path:
            try:
                with open(path,"w",newline="",encoding="utf-8-sig") as f:
                    w=csv.writer(f); w.writerow(("Session ID",*COLUMNS))
                    for row in self.store.session_rows(session_id,-1,oldest_first=True):
                        w.writerow((session_id,*event_row(row)))
                self.feedback.setText("Current connection CSV exported")
            except Exception as e: QMessageBox.warning(self,"Export failed",str(e))

    def closeEvent(self,event):
        self.timer.stop(); self.demo_timer.stop(); self.ui_timer.stop()
        self.stop(); self.store.db.close(); event.accept()
