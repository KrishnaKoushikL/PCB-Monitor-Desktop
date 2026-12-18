import sqlite3, os, uuid
from pathlib import Path
from datetime import datetime

# Old readings table remains intact. New connection sessions capture commands and errors.
BYTE_COLUMNS=("SOH","ID","CMD HEX","Count","Length","Current MSB","Current LSB",
              "Voltage MSB","Voltage LSB","Reserved 1","Reserved 2","Reserved 3","Reserved 4","EOP")
COLUMNS=("Time","Direction","Board","CMD","Parameter","Current","Voltage","Status","Source","Adapter",
         *BYTE_COLUMNS,"Original HEX")

def event_row(event):
    """For display/export only: never infer a frame from raw partial/noise bytes."""
    raw=event["hex"].split()
    cells=raw if len(raw)==14 and event["frame"] else [""]*14
    return [event["time"],event["direction"],event["board"],event["cmd"],event["parameter"],
            event["current"],event["voltage"],event["status"],event["source"],event["adapter"],
            *cells,event["hex"]]

class Storage:
    def __init__(self,path=None):
        self.path=Path(path) if path else Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"PCB_Monitor"/"readings.db"
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path,timeout=0.5)
        self.db.row_factory=sqlite3.Row
        self.db.execute("create table if not exists readings (time text, board integer, cmd integer, current text, voltage text, hex text)")
        self.db.execute("""create table if not exists connection_events (
          id integer primary key, session_id text not null, time text not null,
          direction text, board text, cmd text, parameter text, current text, voltage text,
          status text, source text, adapter text, hex text, frame integer)""")
        self.db.execute("create index if not exists connection_events_session on connection_events(session_id,id)")
        self.db.commit()

    def new_session(self):
        return uuid.uuid4().hex

    def add(self,f):
        self.db.execute("insert into readings values (?,?,?,?,?,?)",tuple(f[k] for k in ("time","board","cmd","current","voltage","hex")))
        self.db.commit()

    def history(self,limit=100):
        return self.db.execute("select * from readings order by rowid desc limit ?",(limit,)).fetchall()

    def add_events(self,session_id,events):
        keys=("time","direction","board","cmd","parameter","current","voltage",
              "status","source","adapter","hex","frame")
        with self.db:
            self.db.executemany("""insert into connection_events
                (session_id,time,direction,board,cmd,parameter,current,voltage,status,source,adapter,hex,frame)
                values (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                [(session_id,*(e[k] for k in keys)) for e in events])

    def session_rows(self,session_id,limit=100,oldest_first=False):
        if not session_id: return iter(())
        order="asc" if oldest_first else "desc"
        return self.db.execute(f"select * from connection_events where session_id=? order by id {order} limit ?",
                               (session_id,limit))
