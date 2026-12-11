from protocol import Parser, encode
from commands import request
class Simulator:
    def __init__(self):
        self.values={i:[1234,4800,0,0] for i in range(1,5)}
    def push(self,board,order,crc):
        return encode(board,1,self.values[board],order,crc)
    def command(self,board,cmd,values,order,crc):
        tx=request(board,cmd,values,order,crc)
        if cmd==3:
            self.values[board]=Parser(order,crc).feed(tx)[0]["raw"]
        return tx,self.push(board,order,crc)
