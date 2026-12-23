"""Self-contained experimental lossless codec; no generated source is executed."""
import json,zlib,struct
from .frontier import transform, data,MAX_BYTES,MAX_FUEL

def flatten(code,lib,depth=0):
    if depth>12 or not isinstance(code,list) or not 1<=len(code)<=12:raise ValueError('program shape')
    out=[]
    for ins in code:
        if not isinstance(ins,list) or not ins:raise ValueError('instruction')
        if ins[0] in lib:out.extend(flatten(lib[ins[0]]['code'],lib,depth+1))
        else:out.append(ins)
        if len(out)>MAX_FUEL:raise ValueError('flattened fuel')
    return out

def runflat(b,flat,undo=False):
    if not 1<=len(flat)<=MAX_FUEL:raise ValueError('program size')
    for ins in (reversed(flat) if undo else flat):b=transform(b,[ins],{},undo)
    return b

def encode(b,code,lib):
    flat=flatten(code,lib);header=json.dumps(flat,separators=(',',':')).encode();payload=zlib.compress(runflat(data(b),flat),9)
    if len(header)>8192:raise ValueError('header size')
    return b'EXN3'+struct.pack('>H',len(header))+header+payload

def decode(blob):
    if not isinstance(blob,bytes) or len(blob)>20000 or len(blob)<7 or blob[:4]!=b'EXN3':raise ValueError('invalid codec')
    size=struct.unpack('>H',blob[4:6])[0]
    if not 1<=size<=8192 or 6+size>=len(blob):raise ValueError('header size')
    try:flat=json.loads(blob[6:6+size]);d=zlib.decompressobj();raw=d.decompress(blob[6+size:],MAX_BYTES+1)
    except (ValueError,zlib.error,RecursionError) as e:raise ValueError('invalid payload') from e
    if not d.eof or d.unused_data or d.unconsumed_tail:raise ValueError('incomplete or excessive payload')
    return runflat(data(raw),flat,True)
