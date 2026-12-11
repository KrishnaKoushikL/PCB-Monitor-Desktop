import sqlite3, os
from pathlib import Path
class Storage:
    def __init__(self):
        self.path=Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"PCB_Monitor"/"readings.db"
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path)
        self.db.execute("create table if not exists readings (time text, board integer, cmd integer, current text, voltage text, hex text)")
        self.db.commit()
    def add(self,f):
        self.db.execute("insert into readings values (?,?,?,?,?,?)",tuple(f[k] for k in ("time","board","cmd","current","voltage","hex")))
        self.db.commit()
    def history(self,limit=100):
        return self.db.execute("select * from readings order by rowid desc limit ?",(limit,)).fetchall()
