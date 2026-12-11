import unittest
from protocol import Parser,encode,scaled
from commands import request
class Test(unittest.TestCase):
 def test_frame(self):
  f=encode(1,1,[1234,4800,0x9966,0]); self.assertEqual(len(f),14); p=Parser(); self.assertEqual(p.feed(f[:7]),[]); a=p.feed(f[7:]+f); self.assertEqual(len(a),2); self.assertEqual(a[0]['current'],'12.34'); self.assertEqual(a[0]['voltage'],'48.00')
 def test_crc(self):
  f=encode(1,1,[1,2,3,4],'little',True); self.assertEqual(len(f),16); self.assertEqual(Parser('little',True).feed(f)[0]['raw'],[1,2,3,4]); self.assertEqual(Parser('little',True).feed(f[:-2]+bytes([f[-2]^1])+f[-1:]),[])
 def test_commands(self):
  self.assertEqual(request(1,2,[],'big',False).hex(),'660102000099'); self.assertEqual(scaled('52.50'),5250)
 def test_noise(self):
  f=encode(4,1,[0,65535,0,0]); self.assertEqual(Parser().feed(b'\x00\xff'+f)[0]['voltage'],'655.35')
if __name__=='__main__': unittest.main()
