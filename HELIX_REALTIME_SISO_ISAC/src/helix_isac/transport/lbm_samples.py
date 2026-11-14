"""Pinned vector8 I/Q16 layout and payload-control contract (Host only).

The reference RTL maps low-half shorts to I7..I0 and high-half to Q7..Q0.
Its 64-bit output is {Q1,Q0,I1,I0}, little-endian within each signed short.
Storage is whole 32-byte vectors. Logical payload may end after 2/4/6/8
samples of the last padded vector. A short raw DMA tail is not that padding.
"""
from dataclasses import dataclass
import struct

@dataclass(frozen=True)
class Profile:
    storage_bytes:int
    samples:int
    control:int

def profile(storage_bytes,samples=None):
    if type(storage_bytes) is not int or not 32<=storage_bytes<=262144 or storage_bytes%32:raise ValueError('whole vector storage required')
    groups=storage_bytes//32;samples=groups*8 if samples is None else samples
    if type(samples) is not int or samples%2 or not (groups-1)*8+2<=samples<=groups*8:raise ValueError('last vector must hold 2/4/6/8 logical samples')
    return Profile(storage_bytes,samples,groups|((samples-(groups-1)*8-2)<<16))

def from_control(storage_bytes,control):
    if type(control) is not int or control<0 or control>>19 or control&0x10000:raise ValueError('reserved bits or odd remainder')
    groups=control&65535
    if not groups or groups!=storage_bytes//32:raise ValueError('control storage mismatch')
    return profile(storage_bytes,(groups-1)*8+((control>>16)&7)+2)

def pairs(raw,p):
    if len(raw)!=p.storage_bytes or from_control(p.storage_bytes,p.control)!=p:raise ValueError('bound profile required')
    output=[]
    for group in range(len(raw)//32):
        v=struct.unpack_from('<16h',raw,group*32);count=min(8,p.samples-group*8)
        for sample in range(0,count,2):output.append(struct.pack('<hhhh',v[7-sample],v[6-sample],v[15-sample],v[14-sample]))
    return output

def vector_storage(samples):
    """Independent distinct signed I/Q vectors, padded to whole storage words."""
    if type(samples) is not int or not 2<=samples<=65536 or samples%2:raise ValueError('even logical complex sample count required')
    result=bytearray()
    for group in range((samples+7)//8):
        lanes=[]
        for quadrature in [0,1]:
            for lane in reversed(range(8)):
                index=group*8+lane;bits=((0x1100 if quadrature==0 else 0x9900)+index*37)&65535
                lanes.append(bits-65536 if bits>=32768 else bits)
        result.extend(struct.pack('<16h',*lanes))
    return bytes(result)
