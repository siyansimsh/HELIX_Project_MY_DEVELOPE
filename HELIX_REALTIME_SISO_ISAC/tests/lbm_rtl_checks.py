"""One HSC, actual SDK0/SDK1 C, fresh MAC/CSR and candidate LBM RTL.

DMA register/cache/device IOC and GPIO transport remain explicit models.
Each device IOC is issued only after the corresponding fresh RTL acceptance.
"""
import ctypes as C,os,sys,time
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.processes import process_identity
from helix_isac.transport.lbm_rtl_model import decode
from dma0_rtl_checks import SdkActor,SdkBridge,main as sdk_main
from test_dma0_binding import BindingDiagnostic
from test_lbm_loader import LbmLoaderTests
from test_ssb_upload import BEGIN,POLL,ABORT


class LbmBridge(SdkBridge):
    def wait(self,path):
        if getattr(self,'waiting_kind',None) not in [91,92,93,96]:return super().wait(path)
        deadline=time.monotonic()+180
        while not path.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('LBM model stop')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.0005)


class LbmActor(SdkActor):
    def load_data(self,root):return checked(load(root/'LBM_RTL_INPUT.json')['payload']).read_bytes()
    def make_loader_callbacks(self):
        self.lbm_cfg=load(self.root/'LBM_RTL_INPUT.json');self.loader_input=self.lbm_cfg['loader_input']
        os.environ['HELIX_LBM_TEST_ROOT']=str(Path(checked(self.loader_input)).parent);LbmLoaderTests.setUpClass()
        self.helper=LbmLoaderTests('runTest');self.helper.lib=LbmLoaderTests.lib;self.ll=self.helper.lib
        d=BindingDiagnostic();assert self.lib.hdb_diagnostics(self.lib.hjd_object(self.bridge.fixture,3),C.byref(d))==0
        self.lf,self.ls=self.helper.fresh(len(self.data),source=self.buffer,bus=d.upload_dma,capacity=d.upload_capacity)
        self.cursor=0;self.address=None;self.pending=[];self.segments=[];self.gpio_rows=[]
        def begin(_,data,length,deadline):
            try:
                self.now();code=self.ll.hll_begin(self.ls,data,length,deadline);self.sync()
                if code==0:self.loaded=C.string_at(data,length);self.events.append('actual_hll_begin')
                return code
            except BaseException as e:self.callback_errors.append(repr(e));return -1
        def poll(_,deadline):
            try:self.now();code=self.ll.hll_poll(self.ls,deadline);self.sync();return code
            except BaseException as e:self.callback_errors.append(repr(e));return -1
        def abort(_):
            try:
                self.events.append(dict(loader_abort_owners=self.info(0,1,2)));self.now();self.ll.hll_abort(self.ls);self.sync()
            except BaseException as e:self.callback_errors.append(repr(e))
        return BEGIN(begin),POLL(poll),ABORT(abort)
    def close(self):self.helper.doCleanups()
    def now(self):self.ll.hjl_now(self.lf,self.bridge.cycle*64//10000)
    def sync(self):
        rows=self.helper.events(self.lf)
        for row in rows[self.cursor:]:
            if row[0]==6:
                assert self.bridge.access(90,row[1],row[3])[1]==0;self.gpio_rows.append(dict(event=row,observation=self.bridge.rows[-1]))
            elif row[:2]==[2,0x18]:self.address=row[3]
            elif row[:2]==[2,0x28]:assert self.address is not None;self.pending.append((self.address,row[3]))
        self.cursor=len(rows)
    def diag(self):return {n:getattr(self.helper.diag(self.ls),n) for n,_ in self.helper.diag(self.ls)._fields_}
    def advance(self,us):assert self.bridge.access(91,0,us)[1]==0;self.now()
    def transfer(self,partial=False):
        address,length=self.pending.pop(0);base=self.diag()['dma_address'];offset=address-base;raw=C.string_at(self.ll.hjl_source(self.lf)+offset,length)
        assert raw==self.data[offset:offset+length] and 0<length<=8192
        n=len(self.segments)+1;words=[]
        for i in range(0,length,32):
            part=raw[i:i+32];words.append(f'{int(i+32>=length):01x}{(1<<len(part))-1:08x}{int.from_bytes(part,"little"):064x}\n')
        pin=self.bridge.work/f'LBM_TX_{n}.hex';atomic_bytes(pin,''.join(words).encode())
        count,response=self.bridge.access(96 if partial else 92,n,len(words));assert response==0 and count==(32 if partial else len(words))
        incoming,_=decode((self.bridge.work/'LBM_INPUT.hex').read_text().splitlines());end=offset+(1024 if partial else length);assert incoming==self.data[:end]
        if not partial:assert self.ll.hjl_done(self.lf,0x1002)==0
        self.segments.append(dict(address=address,offset=offset,sdk_btt=length,accepted_bytes=1024 if partial else length,ioc_injected_after_rtl_acceptance=not partial,input=descriptor(pin),observation=self.bridge.rows[-1]))
    def run_tail(self,case):
        assert self.bridge.access(94)[1]==0
        assert self.arm()==0;command=f'loadSSB {len(self.data)} \n'.encode();self.wire_inputs.append(self.send(command));raw,_=self.received(2);assert raw==command
        assert self.step()==0;ack=self.retire_ascii(16);assert ack['bank'][10]==16 and self.controller_diagnostics()[0]['phase']==4
        parts=[]
        for offset in range(0,len(self.data),8192):
            assert self.step()==0;ticket=self.info(8)[0];assert ticket==3+len(parts)
            self.wire_inputs.append(self.send(self.data[offset:offset+8192]));raw,_=self.received(ticket);parts.append(raw);assert self.step()==0
        assert b''.join(parts)==self.loaded==self.data and self.controller_diagnostics()[0]['phase']==5
        if case!=3:
            self.wire_inputs.append(self.send(b'readReg 0x00000006\n'));assert self.bridge.access(66,1)[1]==0
        assert self.info(0)==[1];self.advance(12);assert self.step()==0 and self.diag()['phase']==4 and len(self.pending)==1
        if case==3:
            self.transfer();assert self.step()==0 and self.diag()['completed']==8192;self.transfer(partial=True)
            assert self.lib.hsc_stop(self.controller)<0;assert self.info(0,1,2)==[5,6,4];self.advance(2)
            for _ in range(3):assert self.lib.hsc_poll_stop(self.controller,self.deadline())>=0
            self.now();assert self.ll.hll_poll_stop(self.ls,self.deadline())==0;assert self.ll.hll_poll_stop(self.ls,self.deadline())==1
            assert self.diag()['phase']==9 and self.diag()['isolated']==1 and self.diag()['completed']==8192
            scheduler,guard,dma=self.all_diagnostics();assert dma['phase']==3 and dma['isolated']==1
            extra=dict(owners_after_stop=self.info(0,1,2),dma0_stop=dma,scheduler=scheduler,guard=guard)
        else:
            for _ in range(128):
                if self.pending:self.transfer()
                code=self.step();assert code>=0
                if code==3:break
                if self.diag()['phase']==5:
                    wait=self.diag()['wait_until']-self.bridge.cycle*64//10000
                    self.advance(max(1,wait+2))
            assert code==3 and self.diag()['phase']==6 and not self.pending
            assert self.bridge.access(93,0,2*((len(self.data)+31)//32))[1]==0
            last=self.info(8)[0];assert self.arm()==0;raw,_=self.received(last+1);assert raw==b'readReg 0x00000006\n'
            assert self.step()==0;bank=self.retire_ascii(0xcafe0006);assert bank['bank'][10]==0xcafe0006 and self.info(4,7,8,9)==[3,4,last+1,3]
            extra=dict(next_bank=bank,next_command_waited_for_loader=True)
        assert C.string_at(self.buffer,len(self.data))==self.data and not self.callback_errors and self.ll.hjl_info(self.lf,1)==0
        libpin=load(checked(self.loader_input))['binary'];path=checked(libpin);inode=path.stat().st_ino
        maps=[line for line in Path('/proc/self/maps').read_text().splitlines() if line.split()[-1]==str(path) and int(line.split()[4])==inode];assert maps
        runtime=self.root/'LOADER_RUNTIME_LIBRARY.json';atomic_json(runtime,dict(binary=libpin,inode=inode,mappings=maps,pid=os.getpid(),process_identity=process_identity(os.getpid())))
        assert self.bridge.access(97,case,len(self.data))[1]==0
        return dict(ack_bank=ack,datagram_lengths=list(map(len,parts)),loader=self.diag(),loader_events=self.helper.events(self.lf),loader_segments=self.segments,loader_gpio_rows=self.gpio_rows,loader_runtime=descriptor(runtime),loader_input=self.loader_input,**extra)

if __name__=='__main__':sdk_main(Path(sys.argv[1]).resolve(),actor_type=LbmActor,bridge_type=LbmBridge,config_name='LBM_RTL_INPUT.json')
