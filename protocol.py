from decimal import Decimal
import binascii

def encode(board, cmd, values=(), order='big', crc=False):
    if board not in range(1,3) or cmd not in (1,2,3) or len(values)!=2: raise ValueError('Invalid header')
    if order not in ("big", "little"): raise ValueError("Invalid byte order")
    if any(not isinstance(v, int) or not 0 <= v <= 65535 for v in values):
        raise ValueError("Values must be unsigned 16-bit integers")
    payload=b''.join(v.to_bytes(2,order) for v in values)
    payload += bytes(4)
    body=bytes([0x66,board,cmd,2,8])+payload
    return body+(binascii.crc_hqx(body,0xffff).to_bytes(2,order) if crc else b'')+b'\x99'

def scaled(value):
    n=Decimal(str(value))*100
    if not n.is_finite() or n!=n.to_integral_value() or not 0<=n<=65535: raise ValueError('Use 0–655.35 with at most two decimals')
    return int(n)

class Parser:
    def __init__(self,order='big',crc=False):
        self.buffer=bytearray(); self.order=order; self.crc=crc
        self.discarded=0; self.invalid=0
    def discard_partial(self):
        n=len(self.buffer); self.discarded+=n; self.buffer.clear()
        return n
    def feed(self,data):
        self.buffer.extend(data); out=[]
        while self.buffer:
            if self.buffer[0]!=0x66:
                del self.buffer[0]; self.discarded+=1; continue
            if len(self.buffer)<5: break
            _,board,cmd,count,length=self.buffer[:5]
            if board not in range(1,3) or cmd not in (1,2,3) or count!=2 or length!=8:
                del self.buffer[0]; self.invalid+=1; self.discarded+=1; continue
            size=6+length+2*self.crc
            if len(self.buffer)<size: break
            f=bytes(self.buffer[:size]); body=f[:5+length]
            if f[-1]!=0x99 or (self.crc and int.from_bytes(f[-3:-1],self.order)!=binascii.crc_hqx(body,0xffff)):
                del self.buffer[0]; self.invalid+=1; self.discarded+=1; continue
            del self.buffer[:size]
            vals=[int.from_bytes(f[i:i+2],self.order) for i in range(5,9,2)]
            out.append(dict(board=board,cmd=cmd,raw=vals,current=f'{vals[0]/100:.2f}' if vals else None,voltage=f'{vals[1]/100:.2f}' if len(vals)>1 else None,hex=f.hex(' ').upper()))
        return out
