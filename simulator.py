from protocol import Parser, encode
from commands import request
class Simulator:
    def __init__(self):
        self.values={i:[1234,4800] for i in range(1,3)}
    def push(self,board,order,crc):
        return encode(board,1,self.values[board],order,crc)
    def command(self,board,cmd,values,order,crc):
        tx=request(board,cmd,values,order,crc)
        if cmd==3:
            self.values[board]=Parser(order,crc).feed(tx)[0]["raw"]
        # Simulator explicitly replies with the same CMD; no invented hardware acknowledgement.
        return tx,encode(board,cmd,self.values[board],order,crc)
