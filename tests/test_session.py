import unittest
from session import ConnectionState
from protocol import Parser,encode
from commands import request,engineering_pair
from simulator import Simulator

def decode(packet): return Parser().feed(packet)[0]
class Clock:
    def __init__(self): self.now=100.0
    def __call__(self): return self.now

class TestSession(unittest.TestCase):
    def setUp(self):
        self.clock=Clock()
        self.s=ConnectionState(clock=self.clock)
    def test_get_match_and_board(self):
        tx=request(1,2,[],'big',False)
        self.s.begin(1,2,0,tx)
        self.assertEqual(self.s.accept(decode(encode(2,2,[1234,4800])))[1],None)
        self.assertIsNotNone(self.s.pending)
        self.assertEqual(self.s.accept(decode(tx))[0],"Possible GET echo; waiting for reply")
        self.assertEqual(self.s.accept(decode(encode(1,1,[1234,4800])))[0],"PUSH")
        self.assertIsNotNone(self.s.pending)
        self.assertEqual(self.s.accept(decode(encode(1,2,[1234,4800])))[0],"GET reply")
        self.assertEqual(self.s.get_pair(1),(1234,4800))
        self.assertIsNone(self.s.pending)
    def test_timeout_stale_and_late_reply(self):
        self.s.accept(decode(encode(1,1,[1234,4800])))
        self.s.begin(1,2,1,request(1,2,[],'big',False))
        self.clock.now+=3
        self.assertIsNotNone(self.s.expire())
        self.assertIsNone(self.s.pending)
        self.assertIn("Unmatched",self.s.accept(decode(encode(1,2,[1234,4800])))[0])
        with self.assertRaises(ValueError): self.s.begin(1,2,1,b'')
        self.clock.now+=3
        self.assertFalse(self.s.fresh(1))
        with self.assertRaises(ValueError): self.s.get_pair(1)
    def test_push_fallback_is_not_setpoint(self):
        self.s.begin(1,2,0,request(1,2,[],'big',False))
        status,p=self.s.accept(decode(encode(1,1,[1234,4800])),allow_push_get=True)
        self.assertIn("not an explicit",status)
        self.assertIsNotNone(p)
        with self.assertRaises(ValueError): self.s.get_pair(1)
    def test_set_echo_and_readback(self):
        self.s.begin(1,2,0,request(1,2,[],'big',False))
        self.s.accept(decode(encode(1,2,[1234,4800])))
        pair=(1550,4800)
        tx=request(1,3,engineering_pair(pair),'big',False)
        self.s.begin(1,3,0,tx,pair)
        self.assertIn("unverified",self.s.accept(decode(tx))[0])
        self.assertEqual(self.s.readings[1],(1234,4800))
        self.clock.now+=3
        self.s.begin(1,2,0,request(1,2,[],'big',False))
        self.assertIn("matches",self.s.accept(decode(encode(1,2,list(pair))))[0])
        self.assertEqual(self.s.get_pair(1),pair)
    def test_simulator_transaction(self):
        sim=Simulator()
        tx,rx=sim.command(1,2,[],'big',False)
        self.s.begin(1,2,0,tx)
        self.s.accept(decode(rx),simulated=True)
        tx,rx=sim.command(1,3,['15.50','48.00'],'big',False)
        self.s.begin(1,3,0,tx,(1550,4800))
        self.assertIn("Simulated SET applied",self.s.accept(decode(rx),simulated=True)[0])
        self.assertEqual(self.s.readings[1],(1550,4800))
    def test_independent_board_health(self):
        self.s.accept(decode(encode(1,1,[1234,4800])))
        self.clock.now+=4
        self.s.accept(decode(encode(2,1,[555,2222])))
        self.clock.now+=2
        self.assertFalse(self.s.fresh(1))
        self.assertTrue(self.s.fresh(2))
    def test_busy(self):
        self.s.begin(1,2,0,b'hello')
        with self.assertRaises(ValueError): self.s.begin(2,2,1,b'world')
