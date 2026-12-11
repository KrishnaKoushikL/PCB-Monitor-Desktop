import unittest
from simulator import Simulator
from protocol import Parser
class TestSimulator(unittest.TestCase):
    def test_set_get_push(self):
        s=Simulator()
        for order in ("big","little"):
            for crc in (False,True):
                _,rx=s.command(1,3,["15.50","52.50","0","0"],order,crc)
                self.assertEqual(Parser(order,crc).feed(rx)[0]["raw"],[1550,5250,0,0])
                _,rx=s.command(1,2,[],order,crc)
                self.assertEqual(rx,s.push(1,order,crc))
                self.assertEqual(s.values[2],[1234,4800,0,0])
