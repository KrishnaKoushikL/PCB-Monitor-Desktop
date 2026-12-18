"""Connection state and conservative request/readback correlation (no Qt needed)."""
from dataclasses import dataclass
from time import monotonic

@dataclass
class Pending:
    board: int
    cmd: int
    parameter: int
    tx: bytes
    deadline: float
    expected: tuple | None = None

class ConnectionState:
    def __init__(self, stale_seconds=5.0, response_seconds=3.0, clock=monotonic):
        self.clock=clock
        self.stale_seconds=stale_seconds
        self.response_seconds=response_seconds
        self.last_seen={}
        self.readings={}
        self.verified_get={}
        self.pending=None
        self.set_requested={}
        self.block_until=0.0

    def fresh(self, board):
        return board in self.last_seen and self.clock()-self.last_seen[board] < self.stale_seconds

    def get_pair(self, board):
        entry=self.verified_get.get(board)
        if entry is None or not self.fresh(board) or self.clock()-entry[1] >= self.stale_seconds:
            raise ValueError("Send GET and receive a fresh CMD 02 reply before SET.")
        return entry[0]

    def begin(self,board,cmd,parameter,tx,expected=None):
        if self.pending is not None:
            raise ValueError("A command is already waiting for a reply.")
        if self.clock()<self.block_until:
            raise ValueError("Waiting for possible late reply. Try again in a moment.")
        if cmd in (2,3):
            self.verified_get.pop(board,None)
        if cmd==3 and expected is not None:
            self.set_requested[board]=tuple(expected)
        self.pending=Pending(board,cmd,parameter,bytes(tx),self.clock()+self.response_seconds,
                             tuple(expected) if expected is not None else None)
        return self.pending

    def expire(self):
        if self.pending and self.clock() >= self.pending.deadline:
            p=self.pending
            self.pending=None
            self.verified_get.pop(p.board,None)
            # A late reply is not a reliable new transaction; no sequence ID in frame.
            self.block_until=self.clock()+self.response_seconds
            return p
        return None

    def accept(self,frame,simulated=False,allow_push_get=False):
        """Return (status, matched pending). Only validated telemetry updates readings."""
        board,cmd=frame["board"],frame["cmd"]
        raw=tuple(frame["raw"])
        packet=bytes.fromhex(frame["hex"])
        now=self.clock()
        p=self.pending
        if cmd==1:
            self.last_seen[board]=now
            self.readings[board]=raw
            if p and p.board==board and p.cmd==2 and allow_push_get and now<p.deadline:
                self.pending=None
                # PUSH is telemetry, not explicit setpoint readback.
                return "PUSH observed after GET; not an explicit reply",p
            return "PUSH",None
        if not p or p.board!=board or p.cmd!=cmd or now>=p.deadline:
            return "Unmatched reply; not applied",None
        if not simulated and packet==p.tx:
            # A loopback/echo is indistinguishable from an identical reply.
            if cmd==2:
                return "Possible GET echo; waiting for reply",None
            self.pending=None
            self.block_until=now+self.response_seconds
            return "SET echo or reply; execution unverified — GET to read back",p
        self.pending=None
        if cmd==2:
            self.last_seen[board]=now
            self.readings[board]=raw
            self.verified_get[board]=(raw,now)
            expected=self.set_requested.pop(board,None)
            if expected is not None:
                return ("GET readback matches requested pair" if expected==raw else "GET readback differs from requested pair"),p
            return "GET reply",p
        if simulated:
            self.last_seen[board]=now
            self.readings[board]=raw
            return "Simulated SET applied",p
        if raw!=p.expected:
            return "SET reply differs; execution unverified — GET to read back",p
        return "SET reply received; verify with GET",p
