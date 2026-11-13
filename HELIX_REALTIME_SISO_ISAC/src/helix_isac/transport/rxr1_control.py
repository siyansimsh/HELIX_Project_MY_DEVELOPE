"""Single-actor RXR1 register owner. Symbolic transport; no SDK/MMIO backend.

The sink must durably save each observation and return a checked descriptor.
It owns storage retention; this owner retains one bounded attempt, never a queue.
"""
from dataclasses import dataclass,asdict
import struct
import time
from ..storage import checked
from .rxm1 import MAX64
from .rxs1 import Status,Binding,PREPARE,START,STOP,SNAPSHOT,MAX_GRIDS
from .rxm_socket import Receiver

MAP_ID,VERSION=0x31525852,0x10000
ID,VER,STATE,FAULTS,COOKIE,NONCE,TICKET,COMMAND,MASKS,CANCEL,INFO,BANK=0,4,8,12,16,24,32,40,44,48,64,256
RELEASE,INFO_LATCH,INFO_RELEASE=5,6,7


class ControlError(ValueError):pass


@dataclass(frozen=True)
class Reply:
    kind:str
    offset:int
    response:int
    value:int=0


class RegisterOwner:
    """Callbacks receive one absolute deadline; no implicit retry or rebind.

    reply offset is software association, not an address echoed by AXI.
    A blocking callback cannot be preempted here; it must enforce its deadline.
    Any failure permits only one best-effort out-of-band cancel attempt.
    """
    def __init__(self,exchange,sink,*,clock=None,timeout_us=25000):
        if type(timeout_us) is not int or not 1<=timeout_us<=10000000:raise ControlError('INVALID_CONTROL_TIMEOUT')
        self.exchange=exchange;self.sink=sink;self.clock=clock or (lambda:time.monotonic_ns()//1000)
        self.timeout_us=timeout_us;self.opened=False;self.last_cookie=0;self.bus_epoch=None;self.info_generation=0
        self.first_error=None;self.busy=False;self.cancel_attempt=None;self.attempt=None;self.ordinal=0

    def _time(self):
        if self.clock()>=self.deadline:raise ControlError('CONTROL_DEADLINE')

    def _io(self,kind,offset,value=0):
        if self.first_error:raise ControlError(self.first_error)
        self._time()
        if len(self.attempt['io'])>=1024:raise ControlError('CONTROL_IO_BUDGET')
        row=dict(kind=kind,offset=offset,value=value,started_us=self.clock(),reply=None)
        self.attempt['io'].append(row)
        reply=self.exchange(kind,offset,value,self.deadline)
        if isinstance(reply,Reply):row['reply']=asdict(reply)
        row['returned_us']=self.clock()
        if self.first_error:raise ControlError(self.first_error)
        if not isinstance(reply,Reply) or reply.kind!=kind or reply.offset!=offset:raise ControlError('TRANSPORT_ASSOCIATION')
        if type(reply.response) is not int or reply.response not in range(4):raise ControlError('INVALID_AXI_RESPONSE')
        if reply.response:raise ControlError('AXI_RESPONSE_'+str(reply.response))
        if type(reply.value) is not int or not 0<=reply.value<=0xffffffff:raise ControlError('INVALID_REGISTER_WORD')
        return reply.value

    def _r(self,offset):return self._io('R',offset)
    def _w(self,offset,value):self._io('W',offset,value)
    def _u64(self,offset,value):self._w(offset,value&0xffffffff);self._w(offset+4,value>>32)

    def _persist(self,phase,**extra):
        record=dict(self.attempt,phase=phase,**extra)
        blobs={}
        for name in ['bank','info']:
            words=self.attempt.get(name+'_words',[])
            if words:blobs[name+'_prefix.bin']=struct.pack('<'+'I'*len(words),*words)
        pin=self.sink(record,blobs);checked(pin)
        return pin

    def cancel(self,reason):
        if self.first_error is None:self.first_error=str(reason)
        if self.cancel_attempt is not None:return self.cancel_attempt
        self.cancel_attempt=dict(reason=self.first_error,status='ATTEMPTED_NOT_CONFIRMED',reply=None,error=None)
        deadline=self.clock()+self.timeout_us
        try:
            reply=self.exchange('W',CANCEL,1,deadline)
            if isinstance(reply,Reply):self.cancel_attempt['reply']=asdict(reply)
            if not isinstance(reply,Reply) or (reply.kind,reply.offset,reply.response)!=('W',CANCEL,0):raise ControlError('CANCEL_TRANSPORT_OR_AXI_ERROR')
            if self.clock()>=deadline:raise ControlError('CANCEL_DEADLINE')
            # B completion acknowledges the frontend write only. RF may be
            # stopped-clock; never turn this into RF_STOP_CONFIRMED.
            self.cancel_attempt['status']='FRONTEND_WRITE_ACCEPTED_RF_STOP_UNKNOWN'
        except Exception as error:self.cancel_attempt['error']=str(error)
        return self.cancel_attempt

    def _run(self,name,body):
        if self.first_error:raise ControlError(self.first_error)
        if self.busy:
            self.first_error='CONTROL_REENTRY';raise ControlError(self.first_error)
        if self.ordinal==MAX64:raise ControlError('CONTROL_ORDINAL_EXHAUSTED')
        self.busy=True;self.ordinal+=1;self.deadline=self.clock()+self.timeout_us
        self.attempt=dict(ordinal=self.ordinal,operation=name,started_us=self.clock(),deadline_us=self.deadline,
            io=[],bank_words=[],bank_mask=0,info_words=[],info_mask=0,status='IN_PROGRESS',error=None)
        try:
            self._persist('intent')
            result=body();self._time()
            self.attempt['status']='PASS';self._persist('terminal')
            return result
        except Exception as error:
            self.cancel(error);self.attempt.update(status='FAILED',error=self.first_error,cancel=self.cancel_attempt)
            try:self._persist('terminal')
            except Exception as sink_error:self.attempt['terminal_sink_error']=str(sink_error)
            raise ControlError(self.first_error) from error
        finally:self.busy=False

    def _healthy(self):
        state=self._r(STATE);faults=self._r(FAULTS)
        if state&~127 or faults or state&4:raise ControlError('RX_REGISTER_FAULT')
        return state

    def _wait(self,predicate):
        for _ in range(512):
            state=self._healthy()
            if predicate(state):return state
        raise ControlError('CONTROL_POLL_LIMIT')

    def open(self):
        def body():
            if self.opened:raise ControlError('OWNER_ALREADY_OPEN')
            if (self._r(ID),self._r(VER))!=(MAP_ID,VERSION):raise ControlError('RX_REGISTER_SCHEMA')
            state=self._healthy()
            if state&0x3e or not state&1 or self._r(MASKS)!=0:raise ControlError('ORPHAN_REGISTER_STATE')
            self._w(COMMAND,INFO_LATCH)
            if not self._healthy()&8:raise ControlError('INFO_LATCH_MISSING')
            for i in range(16):
                self.attempt['info_words'].append(self._r(INFO+4*i));self.attempt['info_mask']|=1<<i
            w=self.attempt['info_words'];u64=lambda i:w[i]|w[i+1]<<32
            if w[:2]!=[0x31495852,0x10010] or w[12:14]!=[15,32] or w[15] or w[2]&~127:raise ControlError('RX_INFO_SCHEMA')
            if w[3] or w[2]&0x3e:raise ControlError('RX_INFO_FAULT_OR_ORPHAN')
            if not u64(4) or u64(4)<=self.info_generation or not u64(10):raise ControlError('INFO_GENERATION_OR_BUS_EPOCH')
            if u64(8) or w[14] not in [0,STOP] or (w[14]==0 and u64(6)!=0):raise ControlError('ORPHAN_SOURCE_COMMAND')
            self._persist('frozen_info_before_release')
            self._u64(COOKIE,u64(4));self._w(COMMAND,INFO_RELEASE)
            if self._healthy()&8 or self._r(MASKS):raise ControlError('INFO_RELEASE_MISSING')
            self._time();self.last_cookie=u64(6);self.info_generation=u64(4);self.bus_epoch=u64(10);self.opened=True
            return dict(last_cookie=self.last_cookie,bus_epoch=self.bus_epoch,info_generation=self.info_generation)
        return self._run('OPEN',body)

    def transact(self,operation,nonce,*,ticket=0):
        def body():
            if not self.opened:raise ControlError('REGISTER_OWNER_NOT_OPEN')
            if type(operation) is not int or operation not in [PREPARE,START,STOP,SNAPSHOT]:raise ControlError('INVALID_RX_OPERATION')
            if any(type(v) is not int or not 0<=v<=MAX64 for v in [nonce,ticket]) or not nonce or (operation==START)!=(ticket!=0):raise ControlError('EXPLICIT_RX_COMMAND_IDENTITY')
            if self.last_cookie==MAX64:raise ControlError('COMMAND_COOKIE_EXHAUSTED')
            self._wait(lambda s:s&1)
            if self._r(MASKS):raise ControlError('DIRTY_STAGING')
            cookie=self.last_cookie+1;self.attempt.update(cookie=cookie,nonce=nonce,ticket=ticket)
            for offset,value in [(COOKIE,cookie),(NONCE,nonce),(TICKET,ticket)]:self._u64(offset,value)
            if self._r(MASKS)!=63:raise ControlError('INCOMPLETE_STAGING')
            self._w(COMMAND,operation);self.last_cookie=cookie
            state=self._wait(lambda s:s&2)
            if not state&16:raise ControlError('BANK_WITHOUT_OWNER')
            for i in range(32):
                self.attempt['bank_words'].append(self._r(BANK+4*i));self.attempt['bank_mask']|=1<<i
            content=struct.pack('<32I',*self.attempt['bank_words'])
            # Preserve a full/partial raw bank even when invalid, late or faulted.
            self._persist('frozen_bank_before_release')
            status=Status.decode(content).healthy()
            self._time();self._healthy()
            if (status.cookie,status.nonce,status.operation)!=(cookie,nonce,operation):raise ControlError('BANK_COMMAND_IDENTITY')
            if operation==PREPARE:
                status.require_quiescent()
                if status.flags!=51 or status.ticket_cookie!=cookie or status.first_sequence!=status.issued_sequence+1 or status.grid_starts==MAX_GRIDS:
                    raise ControlError('INVALID_PREPARE_RESERVATION')
            if operation==STOP:status.require_quiescent()
            self._u64(COOKIE,cookie);self._w(COMMAND,RELEASE)
            self._wait(lambda s:not s&18)
            if self._r(MASKS):raise ControlError('RELEASE_STAGING_RETAINED')
            return content
        return self._run(operation,body)


class SessionController:
    """One control/data actor. Events cross the caller's durable barrier before ACK.

    Source binding/reset and exclusive physical BoardLease are external. There
    is no physical backend here. Socket close never substitutes for FPGA STOP.
    """
    def __init__(self,registers,*,expected_nonce,source_kind,socket_factory,event_sink,failure_sink):
        if type(expected_nonce) is not int or not 1<=expected_nonce<=MAX64:raise ControlError('EXPLICIT_EXPECTED_NONCE')
        if source_kind not in ['RTL_COMPONENT_SIMULATION','LIVE_FPGA_UNQUALIFIED','SAVED_FPGA_BANKS_UNQUALIFIED']:raise ControlError('EXPLICIT_SOURCE_KIND')
        self.registers=registers;self.nonce=expected_nonce;self.source_kind=source_kind
        self.socket_factory=socket_factory;self.event_sink=event_sink;self.receiver=None;self.prepared=None;self.binding=None
        self.failure_sink=failure_sink;self.failure_barrier=None;self.failure_sink_error=None
        self.state='IDLE';self.first_error=None

    def failure_evidence(self):
        record=dict(error=self.first_error,state=self.state,cancel=self.registers.cancel_attempt,receiver=None)
        blobs={}
        if not self.receiver:return record,blobs
        state=self.receiver.snapshot();state['binding']=asdict(state['binding'])
        partial=[]
        for row in state['partial']:
            item={k:v for k,v in row.items() if k!='packets'};item['packets']=[]
            for index,data in row['packets']:
                name=f'partial_{row["sequence"]}_{index}.bin';blobs[name]=data;item['packets'].append(dict(index=index,blob=name))
            partial.append(item)
        pending=[]
        for row in state['pending']:
            e=row.event;item=dict(identifier=row.identifier,status=e.status,sequence=e.sequence,reason=e.reason,missing_packets=e.missing_packets,
                context=asdict(e.context) if e.context else None,partial=[])
            if e.raw is not None:
                name=f'pending_{row.identifier}.bin';blobs[name]=e.raw;item['raw']=name
            for index,data in e.partial_packets:
                name=f'pending_{row.identifier}_{index}.bin';blobs[name]=data;item['partial'].append(dict(index=index,blob=name))
            pending.append(item)
        state['partial']=partial;state['pending']=pending;state['wire_log']=list(self.receiver.log)
        if self.receiver.last_rejected is not None:blobs['rejected_prefix.bin']=self.receiver.last_rejected
        if self.receiver.last_status is not None:blobs['last_status.bin']=self.receiver.last_status
        record['receiver']=state;return record,blobs

    def _fail(self,error):
        if self.first_error is None:self.first_error=str(error)
        self.registers.cancel(self.first_error)
        if self.receiver:self.receiver.stop()
        elif self.prepared:self.prepared.sock.close()
        self.state='FAILED'
        try:
            record,blobs=self.failure_evidence();self.failure_barrier=self.failure_sink(record,blobs);checked(self.failure_barrier)
        except Exception as sink_error:self.failure_sink_error=str(sink_error)
        raise ControlError(self.first_error) from error

    def start(self,peer,*,receive_timeout_us=100000):
        if self.state not in ['IDLE','STOPPED']:raise ControlError('CONTROLLER_STATE')
        # A previous stopped receiver must not hide a newly opened socket from
        # failure cleanup if this START acknowledgement never arrives.
        self.receiver=None;self.prepared=None
        try:
            prepare=self.registers.transact(PREPARE,self.nonce);p=Status.decode(prepare)
            self.prepared=self.socket_factory()  # Before START: configure overflow reporting before traffic.
            start=self.registers.transact(START,self.nonce,ticket=p.cookie);s=Status.decode(start)
            self.binding=Binding.from_banks(prepare,start,expected_nonce=self.nonce,prepare_cookie=p.cookie,start_cookie=s.cookie,
                source_kind=self.source_kind,command_fault=False) # Owner read live faults before releasing each bank.
            self.receiver=Receiver(self.prepared,peer,self.binding,timeout_us=receive_timeout_us)
            self.state='RUNNING';return self.binding
        except Exception as error:self._fail(error)

    def _save_events(self):
        for pending in self.receiver.peek():
            barrier=self.event_sink(pending,self.binding);checked(barrier)
            self.receiver.acknowledge([pending.identifier])

    def poll(self):
        if self.state!='RUNNING':raise ControlError('CONTROLLER_NOT_RUNNING')
        try:
            count=self.receiver.poll();self._save_events();return count
        except Exception as error:self._fail(error)

    def stop(self):
        if self.state!='RUNNING':raise ControlError('CONTROLLER_NOT_RUNNING')
        try:
            content=self.registers.transact(STOP,self.nonce);s=Status.decode(content)
            self.receiver.observe_status(content,expected_cookie=s.cookie,command_fault=False)
            # Hardware egress completion does not mean Host/socket drain. Caller
            # must keep polling until its explicit bounded collection deadline.
            self.state='SOURCE_STOPPED';return s
        except Exception as error:self._fail(error)

    def drain(self):
        if self.state!='SOURCE_STOPPED':raise ControlError('SOURCE_STOP_REQUIRED')
        try:count=self.receiver.poll();self._save_events();return count
        except Exception as error:self._fail(error)

    def finish(self):
        if self.state!='SOURCE_STOPPED':raise ControlError('SOURCE_STOP_REQUIRED')
        try:
            self._save_events()
            if not self.receiver.finish():raise ControlError('RECEIVER_FINALIZATION_FAILED')
            self._save_events();self.state='STOPPED';return self.receiver.snapshot()
        except Exception as error:self._fail(error)
