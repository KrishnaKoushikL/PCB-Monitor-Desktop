import unittest
from simulator import Simulator
from protocol import Parser
from commands import selected_set, approved_limits
class TestSimulator(unittest.TestCase):
    def test_set_get_push(self):
        s=Simulator()
        for order in ("big","little"):
            for crc in (False,True):
                _,rx=s.command(1,3,["15.50","52.50"],order,crc)
                self.assertEqual(Parser(order,crc).feed(rx)[0]["raw"],[1550,5250])
                self.assertEqual(Parser(order,crc).feed(rx)[0]["cmd"],3)
                _,rx=s.command(1,2,[],order,crc)
                f=Parser(order,crc).feed(rx)[0]
                self.assertEqual(f["cmd"],2)
                self.assertEqual(f["raw"],[1550,5250])
                self.assertEqual(Parser(order,crc).feed(s.push(1,order,crc))[0]["raw"],[1550,5250])
                self.assertEqual(s.values[2],[1234,4800])
    def test_limits(self):
        limits=approved_limits([("0","20"),("40","55")])
        self.assertEqual(selected_set([1234,4800],0,"15.50",limits),[1550,4800])
        self.assertEqual(selected_set([1234,4800],1,"52.50",limits),[1234,5250])
        for value in ("21","NaN","1.234","","-1"):
            with self.assertRaises(ValueError): selected_set([1234,4800],0,value,limits)
        with self.assertRaises(ValueError): selected_set([1234,6000],0,"15",limits)
        with self.assertRaises(ValueError): approved_limits([("20","5"),("40","50")])
        with self.assertRaises(ValueError): approved_limits([("",""),("40","50")])
