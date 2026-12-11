from protocol import encode,scaled

def request(board,cmd,values,order,crc):
    if cmd==2: return encode(board,2,(),order,crc)
    if cmd==3 and len(values)==4: return encode(board,3,[scaled(values[0]),scaled(values[1]),int(values[2]),int(values[3])],order,crc)
    raise ValueError('Unsupported prototype command')
