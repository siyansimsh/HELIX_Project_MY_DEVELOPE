"""Real retained C/HSC/MAC control of TGP1/TCR1 and complete TX DSP."""
import ctypes as C
from pathlib import Path
import time,zlib
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.transport.rxr1_control import Reply,ControlError
from helix_isac.transport.tx_register_control import TxRegisterOwner
from helix_isac.transport.platform_mac import decode_xgmii
from tx72_sdk_checks import Tx72Actor,Tx72Bridge,READ,WRITE
from dma0_rtl_checks import main


class ContinuousBridge(Tx72Bridge):
    def __init__(self,root,*args):
        super().__init__(root,*args);regions=load(root/'TX72_DSP_INPUT.json')['control_regions']
        def locate(address):
            for r in regions:
                if r['base']<=address<r['base']+r['bytes']and address%4==0:return r,address-r['base']
            raise ControlError('address outside explicitly declared bench C routes')
        def read(_,address,out):
            try:
                r,off=locate(address);operation={'sm':120,'profile':124,'command':128}[r['name']]
                out[0],response=self.access(operation,off)
                self.rows[-1].update(original_handler_address=address,symbolic_control_region=r['name'])
                return 0 if response==0 else -1
            except BaseException as e:self.errors.append(repr(e));return -1
        def write(_,address,value):
            try:
                r,off=locate(address);operation={'sm':121,'profile':125,'command':129}[r['name']]
                _,response=self.access(operation,off,value)
                self.rows[-1].update(original_handler_address=address,symbolic_control_region=r['name'])
                return 0 if response==0 else -1
            except BaseException as e:self.errors.append(repr(e));return -1
        self.handler_callbacks=READ(read),WRITE(write),self.handler_callbacks[2]
        assert self.lib.hjt_configure(*self.handler_callbacks,None)==0
        device_capacity=getattr(self.lib,'hjd_event_capacity',None)
        if device_capacity is None:raise ControlError('TX_NATIVE_FIXTURE_TRACE_CAPACITY_ABI')
        device_capacity.argtypes=[];device_capacity.restype=C.c_uint32
        self.fixture_trace_limits=dict(tx_handler_events=int(self.lib.hjt_info(9)),dma_device_events=int(device_capacity()))
        if self.fixture_trace_limits['tx_handler_events']<4096 or self.fixture_trace_limits['dma_device_events']<65536:
            raise ControlError('TX_NATIVE_FIXTURE_TRACE_BUDGET')
    def wait(self,path):
        # Wall transport budget for a model callback. Production/model
        # operation deadlines remain separate and are recorded by the owner.
        if getattr(self,'waiting_kind',None)not in [91,124,125,126,127,128,129,130]:return super().wait(path)
        # Preserve the already qualified finite-DSP bridge's91/126 policy:
        # a millisecond of dense DSP model clocks is expensive in XSim.
        deadline=time.monotonic()+(1800 if self.waiting_kind in [91,126]else 180)
        while not path.exists():
            if(self.work/'BRIDGE_EXIT').exists()or(self.root/'STOP_REQUEST.json').exists():raise InterruptedError('continuous DSP group stopped')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.0005)


class ContinuousActor(Tx72Actor):
    def __init__(self,*args):
        self.tcc_io=[];self.tcc_banks=[];self.tcc_barriers=[];self.tx_owner=None;self.tcc_final=False
        super().__init__(*args)
    @property
    def expected_handler_counts(self):
        return (8+len(self.tcc_io),5+sum(r['kind']=='R'for r in self.tcc_io),5+sum(r['kind']=='W'for r in self.tcc_io),1)
    def wire_frames(self):
        assert self.bridge.access(130)[1]==0
        return decode_xgmii((self.root/'work/XGMII.hex').read_text().splitlines())[0]
    def read_register(self,address):
        # Learn the response from the actual SDK TX buffer and verify its
        # complete newly emitted MAC frame/FCS; never supply an expected CSR.
        before=len(self.wire_frames());raw=f'readReg {address}\n'.encode()
        assert self.arm()==0;ticket=self.info(8)[0];self.wire_inputs.append(self.send(raw));received,received_pin=self.received(ticket)
        if received!=raw:raise ControlError('TX_NATIVE_READ_COMMAND_RX_MISMATCH')
        code=self.step();sdk_state=self.info(2,12)
        if code!=0 or sdk_state!=[3,4]:
            handler=[int(self.lib.hjt_info(i))for i in range(11)]
            record=dict(command=raw.decode(),c_address=address,received=received_pin,step_code=code,sdk_state=sdk_state,
                handler_info=handler,handler_trace_tail=[[int(self.lib.hjt_event(i,j))for j in range(3)]for i in range(max(0,handler[8]-32),handler[8])],
                controller=self.controller_diagnostics(),fixture_trace_limits=self.bridge.fixture_trace_limits,
                hardware_accessed=False,rf_operations=0)
            atomic_json(self.root/f'CONTROL_READ_FAILURE_{len(self.tcc_io):04d}.json',record)
            raise ControlError(f'TX_NATIVE_READ_DISPATCH_FAILED code={code} sdk={sdk_state} handler_fault={handler[2]} trace={handler[8]}/{handler[9]} exhausted={handler[10]}')
        payload=C.string_at(self.lib.hjd_buffer(self.bridge.fixture,1),4);value=int.from_bytes(payload,'little')
        bank=self.retire_ascii(value);frames=self.wire_frames();assert len(frames)==before+1
        wire=frames[-1];assert wire[-4:]==zlib.crc32(wire[:-4]).to_bytes(4,'little')and wire[42:46]==payload
        assert int.from_bytes(wire[38:40],'big')==12,'actual UDP payload is exactly4 bytes'
        ordinal=len(self.tcc_io);path=self.root/f'control_wire/READ_{ordinal:04d}.bin';atomic_bytes(path,wire)
        return int.from_bytes(wire[42:46],'little'),dict(frame=descriptor(path),mac_frame_ordinal=before+1,rx_ticket=ticket,actual_hle_bank=bank,actual_c_tx_payload_hex=payload.hex())
    def configure_tx(self,cfg):
        assert self.bridge.access(127,0,1)[1]==0
        dsp=load(self.root/'TX72_DSP_INPUT.json');regions={r['name']:r for r in dsp['control_regions']}
        def channel(lane):
            def exchange(kind,offset,value,deadline):
                address=regions[lane]['base']+offset;first=self.bridge.serial+1
                row=dict(lane=lane,kind=kind,offset=offset,value=value,c_address=address,model_deadline_us=deadline,first_native_serial=first,reply=None)
                self.tcc_io.append(row)
                if kind=='R':data,wire=self.read_register(address);row['wire']=wire
                else:self.command(f'writeReg {address} {value}\n'.encode());data=0
                row.update(last_native_serial=self.bridge.serial,reply=data,model_completed_cycle=self.bridge.cycle)
                return Reply(kind,offset,0,data)
            return exchange
        def sink(attempt,blobs):
            folder=self.root/'tcc_barriers'/f'{len(self.tcc_barriers)+1:03d}_{attempt["ordinal"]}_{attempt["phase"]}';folder.mkdir(parents=True)
            saved={}
            for name,data in blobs.items():
                path=folder/name;atomic_bytes(path,data);saved[name]=descriptor(path)
            path=folder/'ATTEMPT.json';atomic_json(path,dict(attempt,blobs=saved));pin=descriptor(path);self.tcc_barriers.append(pin);return pin
        self.tx_owner=TxRegisterOwner(channel('profile'),channel('command'),sink,nonce=dsp['frontend_nonce'],
            clock=lambda:self.bridge.cycle*64//10000,timeout_us=25000,
            stop=lambda:(self.root/'STOP_REQUEST.json').exists()or(self.root/'work/BRIDGE_EXIT').exists())
        self.tx_owner.configure();self.save_bank('bootstrap',self.tx_owner.open());self.save_bank('arm',self.tx_owner.arm())
        # Only stage the final sequence. The RF END remains unissued until
        # after_grid observes both real whole-grid admissions below.
        self.tx_owner.prepare_end(2)
    def save_bank(self,label,bank):
        path=self.root/f'TCC1_BANK_{label}.hex';atomic_bytes(path,(''.join(f'{w:08x}\n'for w in bank.words)).encode());self.tcc_banks.append(descriptor(path));return bank
    def after_grid(self,slot):
        if slot==0:return
        assert slot==1
        # Both actual whole-grid admission observations precede END. No
        # per-frame P3 drain, RF-clock pause or constructed credit is used.
        self.save_bank('end',self.tx_owner.end(2))
        assert self.bridge.access(126,1,247552)[1]==0
        final=self.save_bank('final',self.tx_owner.snapshot())
        assert final.stages==(2,2,2,2,2,2)and final.flags&8
        self.tcc_final=True
    def close(self):
        try:
            if self.tx_owner is not None:
                atomic_json(self.root/'HOST_TCC1_QA.json',dict(status='PASS_SAME_SDK_MAC_TCR1_TCC1_FULL_DSP_CONTROL'if self.tcc_final and self.tx_owner.first_error is None else'INCOMPLETE_OR_FAILED',
                    nonce=self.tx_owner.nonce,epoch=self.tx_owner.epoch,first_error=self.tx_owner.first_error,
                    cancel=self.tx_owner.cancel_attempt,banks=self.tcc_banks,io=self.tcc_io,barriers=self.tcc_barriers,
                    model_clock='sampled actual UDP cycles*6.4ns; callback wall budget is separate',
                    fixture_trace_limits=self.bridge.fixture_trace_limits,
                    handler_trace_used=int(self.lib.hjt_info(8)),handler_trace_exhausted=bool(self.lib.hjt_info(10)),
                    device_trace_used=int(self.lib.hjd_info(self.bridge.fixture,19)),device_trace_violations=int(self.lib.hjd_info(self.bridge.fixture,20)),
                    operation_timeout_model_us=self.tx_owner.timeout_us,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False))
        finally:super().close()


if __name__=='__main__':main(Path(__import__('sys').argv[1]).resolve(),actor_type=ContinuousActor,bridge_type=ContinuousBridge,config_name='TX72_LBM_INPUT.json')
