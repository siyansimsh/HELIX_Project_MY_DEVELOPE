"""Loopback protocol peer, explicitly synthetic; it cannot contact hardware."""
from __future__ import annotations
from collections import Counter
import hashlib
from pathlib import Path
import selectors
import socket
import struct
import threading
import time
import numpy as np
from helix_isac.storage import atomic_json


def identity_rx(tx: bytes) -> bytes:
    """Canonical identity-grid scaling model, TX /16384 -> RX /1024.

    This models neither OFDM synchronization nor the physical RF path.
    Rounding is half away from zero, matching helix_host.archive synthetic.
    """
    values = np.frombuffer(tx, dtype='<i2').astype(float)
    packed = (np.sign(values)*np.floor(np.abs(values)/16+.5)).astype('<i2')
    return packed.tobytes()


class ProtocolPeer:
    def __init__(self, root: Path, *, scenario='success'):
        self.root,self.scenario=root,scenario
        self.sockets={}
        for name in ('control','data','metadata'):
            s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            s.bind(('127.0.0.1',0));s.setblocking(False)
            self.sockets[name]=s
        self.ports={k:s.getsockname()[1] for k,s in self.sockets.items()}
        self.selector=selectors.DefaultSelector()
        for name,s in self.sockets.items():self.selector.register(s,selectors.EVENT_READ,name)
        self.stop_event=threading.Event()
        self.thread=threading.Thread(target=self._run,name='isac-synthetic-udp-peer',daemon=True)
        self.events=[];self.commands=Counter();self.client_ports={k:set() for k in self.sockets}
        self.registers={0xB000A000:0,0xB0011048:0,0xB001104c:3,
                        **{k:0x80000000 for k in (0xB0011040,0xB0011044,0xB0011050,0xB0011054)}}
        self.frames=0;self.armed=False;self.rx_enabled=False;self.tx_pending=None
        self.latest_tx=None;self.data_client=None;self.ssb_remaining=0;self.ssb_bytes=0
        self.pending_rx_frame=None
        self.tx_rows=[];self.error=None

    def __enter__(self):self.thread.start();return self
    def __exit__(self,*_):
        self.stop_event.set();self.thread.join(timeout=5)
        self.selector.close()
        for s in self.sockets.values():s.close()
        if self.thread.is_alive():raise RuntimeError('synthetic peer thread failed to stop')
        atomic_json(self.root/'EMULATOR_RECEIPT.json',dict(scope='SYNTHETIC_UDP_PROTOCOL_ONLY',
            scenario=self.scenario,commands=dict(self.commands),events=self.events,frames=self.frames,
            client_ports={k:sorted(v) for k,v in self.client_ports.items()},tx=self.tx_rows,
            ssb_bytes=self.ssb_bytes,rx_enabled_after=self.rx_enabled,error=self.error,
            hardware_accessed=False,rf_operations=0))

    def event(self,name,**fields):
        self.events.append(dict(event=name,host_monotonic_ns=time.monotonic_ns(),**fields))

    def _run(self):
        try:
            while not self.stop_event.is_set():
                for key,_ in self.selector.select(.02):
                    data,address=key.fileobj.recvfrom(65536)
                    name=key.data;self.client_ports[name].add(address[1])
                    if name=='control':self._control(data,address)
                    elif name=='data':self._data(data,address)
                    else:raise ValueError('unexpected metadata traffic')
        except Exception as exc:
            self.error=f'{type(exc).__name__}: {exc}'
            self.stop_event.set()

    def reply(self,address,value):
        self.sockets['control'].sendto(struct.pack('<I',value),address)

    def _control(self,data,address):
        if self.ssb_remaining:
            self.ssb_remaining-=len(data);self.ssb_bytes+=len(data)
            if self.ssb_remaining<0:raise ValueError('SSB overrun')
            return
        words=data.decode('ascii').split();command=words[0];args=words[1:]
        self.commands[command]+=1
        self.event(command,args=args,client_port=address[1])
        if command=='initPlatform':
            self.frames=0;self.armed=False;self.rx_enabled=False;self.reply(address,0x00302e31)
        elif command=='writeReg':
            a,v=int(args[0],16),int(args[1]);self.registers[a]=v
            if a==0xB000C008:self.armed=v==0x50330001
        elif command=='readReg':
            a=int(args[0],16)
            if a==0xB000C00C:
                if self.scenario=='lost_status_reply' and self.frames>=2:return
                value=0xD3000000 | (0x10000 if self.armed else 0) | self.frames*0x1111
                if self.scenario=='p3_starvation' and self.frames>=2:value|=1<<20
                self.reply(address,value)
            else:self.reply(address,self.registers.get(a,0))
        elif command=='enableRX':self.rx_enabled=bool(int(args[0]))
        elif command=='triggerTX':
            if self.tx_pending is not None:raise ValueError('TX began before preceding complete')
            if int(args[0])!=97440:raise ValueError('wrong TX grid size')
            self.tx_pending=bytearray();self.registers[0xB000A000]=0;self.reply(address,16)
        elif command=='triggerRX':
            if [int(x) for x in args]!=[97440,0,0,0,1]:raise ValueError('RX transfer grammar changed')
            if not self.rx_enabled:raise ValueError('RX not enabled')
            self.reply(address,16)
            self.pending_rx_frame=self.commands['triggerTX']
            self._maybe_rx()
        elif command=='loadSSB':
            self.ssb_remaining=int(args[0]);self.reply(address,16)
        elif command in ('configUDPServer','changeTXsplit','changeRXsplit','setNyquistZone','setNCOfreq'):
            pass
        else:raise ValueError('unmodeled control command '+command)

    def _data(self,data,address):
        if self.tx_pending is None:raise ValueError('data without triggerTX')
        self.data_client=address;self.tx_pending.extend(data)
        if len(self.tx_pending)>97440:raise ValueError('TX byte overrun')
        if len(self.tx_pending)==97440:
            value=bytes(self.tx_pending);self.tx_pending=None;self.frames+=1
            if self.frames==1 and self.rx_enabled:raise ValueError('priming had RX enabled')
            if self.frames>1 and not self.rx_enabled:raise ValueError('measured TX had RX disabled')
            self.latest_tx=value;self.registers[0xB000A000]=1
            self.tx_rows.append(dict(frame_number=self.frames,sha256=hashlib.sha256(value).hexdigest(),
                                     rx_enabled=self.rx_enabled,client_port=address[1]))
            self.event('TX_BYTES_COMPLETE_SYNTHETIC_COUNTER_INCREMENT',frame_number=self.frames)
            if self.scenario=='stop_after_priming' and self.frames==1:
                (self.root/'STOP_REQUEST.json').touch(exist_ok=False)
            self._maybe_rx()

    def _maybe_rx(self):
        if self.pending_rx_frame is None or self.frames<self.pending_rx_frame:return
        if self.frames!=self.pending_rx_frame:raise ValueError('RX transfer overtaken by another TX')
        target=self.pending_rx_frame;self.pending_rx_frame=None
        if self.scenario!='timeout_no_data':
            raw=identity_rx(self.latest_tx)
            packets=[raw[i:i+8192] for i in range(0,len(raw),8192)]
            if self.scenario=='timeout_partial':packets=packets[:-1]
            for packet in packets:self.sockets['data'].sendto(packet,self.data_client)
            self.event('RX_SYNTHETIC_GRID_SENT',tx_frame_number=target,raw_sha256=hashlib.sha256(raw).hexdigest())
        if self.scenario=='stop_after_first':
            # A stop marker is a request, not an evidence receipt. Never fsync
            # on the protocol receive thread and delay the next control reply.
            (self.root/'STOP_REQUEST.json').touch(exist_ok=False)
