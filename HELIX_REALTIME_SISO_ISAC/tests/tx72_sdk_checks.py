"""One HSC/SDK actor with original TX handlers and actual fresh SM CSR callbacks."""
import ctypes as C,sys,time,zlib,os
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_bytes,atomic_json
from helix_isac.processes import process_identity
from helix_isac.transport.shared_control_rx import udp_body
from helix_isac.transport.control_rx_ingress import xgmii
from dma0_rtl_checks import main
from lbm_rtl_checks import LbmActor
from lbm_sample_checks import SampleBridge
from test_tx72_handlers import READ,WRITE,DELAY

class Tx72Bridge(SampleBridge):
    def __init__(self,root,*args):
        super().__init__(root,*args);cfg=load(root/'TX72_INPUT.json');base=cfg['sm_base']
        def read(_,address,out):
            try:
                assert base<=address<base+28 and address%4==0
                out[0],response=self.access(120,address-base)
                self.rows[-1]['original_handler_address']=address
                return 0 if response==0 else -1
            except BaseException as error:self.errors.append(repr(error));return -1
        def write(_,address,value):
            try:
                assert base<=address<base+28 and address%4==0
                _,response=self.access(121,address-base,value)
                self.rows[-1]['original_handler_address']=address
                return 0 if response==0 else -1
            except BaseException as error:self.errors.append(repr(error));return -1
        def delay(_,value):
            try:return 0 if self.access(122,0,value)[1]==0 else -1
            except BaseException as error:self.errors.append(repr(error));return -1
        self.handler_callbacks=READ(read),WRITE(write),DELAY(delay)
        self.lib.hjt_configure.argtypes=[READ,WRITE,DELAY,C.c_void_p]
        self.lib.hjt_attach.argtypes=[C.c_void_p,C.c_void_p]
        self.lib.hjt_info.argtypes=[C.c_uint32];self.lib.hjt_info.restype=C.c_uint64
        self.lib.hjt_event.argtypes=[C.c_uint32,C.c_uint32];self.lib.hjt_event.restype=C.c_uint64
        assert self.lib.hjt_configure(*self.handler_callbacks,None)==0
        # The inherited main calls this attribute after creating the SDK object.
        self.lib.hjd_attach=self.lib.hjt_attach
    def wait(self,path):
        if getattr(self,'waiting_kind',None) not in [120,121,122,123]:return super().wait(path)
        deadline=time.monotonic()+180
        while not path.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('TX72 bridge stop')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.0005)

class Tx72Actor(LbmActor):
    expected_handler_counts=(8,5,5,1)
    def configure_tx(self,cfg):
        pass
    def after_grid(self,slot):
        pass
    def command(self,raw,expected=None):
        assert self.arm()==0;ticket=self.info(8)[0]
        self.wire_inputs.append(self.send(raw));received,_=self.received(ticket);assert received==raw
        before=self.info(22)[0];code=self.step()
        if code<0:
            info=[self.lib.hjt_info(i) for i in range(9)]
            atomic_json(self.root/'TX72_HANDLER_FAILURE.json',dict(command=raw.decode(),code=code,
                controller=self.controller_diagnostics(),handler_info=info,
                handler_journal=[[self.lib.hjt_event(i,j) for j in range(3)] for i in range(info[8])],
                callback_errors=self.callback_errors+self.bridge.errors,source_tail=self.bridge.rows[-12:]))
        assert code>=0
        if expected is None:
            for _ in range(16):
                if code:break
                code=self.step();assert code>=0
            assert code==2 and self.info(22)[0]==before
            return None
        assert code==0
        return self.retire_ascii(expected)
    def rf_send(self,raw):
        self.wire_serial+=1;ordinal=self.wire_serial
        body=udp_body(raw,10001).ljust(60,b'\0');frame=body+zlib.crc32(body).to_bytes(4,'little');words=xgmii(frame)
        pin=self.root/f'fresh/TX72_WIRE_{ordinal}.bin';atomic_bytes(pin,frame)
        atomic_bytes(self.bridge.work/f'BULK_WIRE_{ordinal}.hex',''.join(f'{control:02x}{data:016x}\n' for data,control in words).encode())
        assert self.bridge.access(62,ordinal,len(words))[1]==0
        return descriptor(pin)
    def run_tail(self,case):
        assert case==0 and self.bridge.access(94)[1]==0
        assert self.arm()==0;command=f'loadSSB {len(self.data)} \n'.encode();self.wire_inputs.append(self.send(command));raw,_=self.received(2);assert raw==command
        assert self.step()==0;ack=self.retire_ascii(16);parts=[]
        for offset in range(0,len(self.data),8192):
            assert self.step()==0;ticket=self.info(8)[0]
            self.wire_inputs.append(self.send(self.data[offset:offset+8192]));raw,_=self.received(ticket);parts.append(raw);assert self.step()==0
        assert b''.join(parts)==self.loaded==self.data
        self.advance(12)
        for _ in range(128):
            if self.pending:self.transfer()
            code=self.step();assert code>=0
            if code==3:break
            if self.diag()['phase']==5:
                self.advance(max(1,self.diag()['wait_until']-self.bridge.cycle*64//10000+2))
        assert code==3 and self.diag()['phase']==6 and not self.pending
        assert self.bridge.access(93,0,2*((len(self.data)+31)//32))[1]==0
        cfg=load(self.root/'TX72_INPUT.json');base=cfg['sm_base']
        self.command(f'readReg {base}\n'.encode(),0)
        assert self.bridge.access(97,case,len(self.data))[1]==0
        self.configure_tx(cfg)
        self.command(f'writeReg {base+16} 12180\n'.encode())
        self.command(f'writeReg {base+20} 8\n'.encode())
        self.command(f'readReg {base+16}\n'.encode(),12180)
        self.command(f'readReg {base+20}\n'.encode(),8)
        self.command(b'triggerTX 194880\n',16)
        self.command(f'readReg {base+24}\n'.encode(),24360)
        rf_inputs=[]
        for slot,pin in enumerate(cfg['canonical_grids']):
            grid=checked(pin).read_bytes()
            for offset in range(0,len(grid),8192):rf_inputs.append(self.rf_send(grid[offset:offset+8192]))
            assert self.bridge.access(123,0,(slot+1)*12180)[1]==0
            self.after_grid(slot)
        self.command(f'readReg {base}\n'.encode(),0x40000001)
        assert self.bridge.access(123,1,24360)[1]==0
        handler_info=[self.lib.hjt_info(i) for i in range(9)]
        journal=[[self.lib.hjt_event(i,j) for j in range(3)] for i in range(handler_info[8])]
        assert handler_info[2]==0 and handler_info[3:7]==list(self.expected_handler_counts)
        path=checked(load(checked(self.loader_input))['binary']);inode=path.stat().st_ino
        maps=[line for line in Path('/proc/self/maps').read_text().splitlines() if line.split()[-1]==str(path) and int(line.split()[4])==inode];assert maps
        runtime=self.root/'LOADER_RUNTIME_LIBRARY.json';atomic_json(runtime,dict(binary=descriptor(path),inode=inode,mappings=maps,pid=os.getpid(),process_identity=process_identity(os.getpid())))
        return dict(ack_bank=ack,loader=self.diag(),loader_input=self.loader_input,loader_runtime=descriptor(runtime),
                    loader_segments=self.segments,actual_hjt_attach=True,handler_info=handler_info,
                    handler_journal=journal,rf_inputs=rf_inputs,datagram_lengths=list(map(len,parts)))

if __name__=='__main__':main(Path(sys.argv[1]).resolve(),actor_type=Tx72Actor,bridge_type=Tx72Bridge,config_name='TX72_LBM_INPUT.json')
