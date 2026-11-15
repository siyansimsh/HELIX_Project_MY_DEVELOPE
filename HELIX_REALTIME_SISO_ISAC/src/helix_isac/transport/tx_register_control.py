"""Single-actor TGP1/TCR1 callback backend; no physical MMIO or RF authority."""
from dataclasses import asdict
import copy,struct,time
from ..storage import checked
from .rxr1_control import Reply,ControlError
from .tx_continuous_bank import Bank
from .tx_profile_model import TOKEN,WORDS

MAX64=(1<<64)-1
ID,VER,STATE,FAULTS,STAGE,ACTION,CANCEL,MASKS,INFO,BANK=0,4,8,12,16,64,68,72,128,256
SUBMIT,RELEASE,INFO_LATCH,INFO_RELEASE=1,2,3,4


class TxRegisterOwner:
    """One explicit operation nonce, one configuration and one ARM lifetime.

    Reply.offset is callback association, not an address echoed by AXI. A
    blocking callback/sink must enforce its deadline; this actor cannot preempt
    it. Frozen observations are not current BOOT/reset/phase qualification.
    """
    def __init__(self,profile_exchange,command_exchange,sink,*,nonce,clock=None,timeout_us=25000,stop=None):
        if type(nonce)is not int or not 1<=nonce<=MAX64:raise ControlError('TX_EXPLICIT_NONCE')
        if type(timeout_us)is not int or not 1<=timeout_us<=10000000:raise ControlError('TX_TIMEOUT')
        self.channels={'profile':profile_exchange,'command':command_exchange};self.sink=sink;self.nonce=nonce
        self.clock=clock or(lambda:time.monotonic_ns()//1000);self.stop=stop or(lambda:False);self.timeout_us=timeout_us
        self.busy=self.configured=self.opened=self.arm_issued=self.ended=self.closed=False
        self.last_cookie=self.ordinal=self.epoch=self.info_generation=0;self.bus_epoch=None
        self.first_error=self.attempt=self.cancel_attempt=self.last_time=self.barrier=None
        self._prepared_end=None

    def __copy__(self):raise ControlError('TX_OWNER_NOT_COPYABLE')
    def __deepcopy__(self,memo):return self.__copy__()
    def _now(self):
        t=self.clock()
        if type(t)is not int or t<0 or self.last_time is not None and t<self.last_time:raise ControlError('TX_CLOCK_REGRESSED')
        self.last_time=t;return t
    def _time(self):
        if self.stop():raise ControlError('STOPPED_BY_REQUEST')
        if self._now()>=self.deadline:raise ControlError('TX_DEADLINE')
    def _io(self,lane,kind,offset,value=0):
        if self.first_error is not None:raise ControlError(self.first_error)
        self._time()
        if len(self.attempt['io'])>=512:raise ControlError('TX_IO_BUDGET')
        row=dict(lane=lane,kind=kind,offset=offset,value=value,wstrb=15 if kind=='W'else None,started_us=self._now(),reply=None)
        self.attempt['io'].append(row)
        if kind=='W':self.attempt['write_may_have_executed']=True
        reply=self.channels[lane](kind,offset,value,self.deadline)
        row['returned_us']=self._now()
        if isinstance(reply,Reply):row['reply']=asdict(reply)
        if self.first_error is not None:raise ControlError(self.first_error)
        if not isinstance(reply,Reply)or(reply.kind,reply.offset)!=(kind,offset):raise ControlError('TX_REPLY_ASSOCIATION')
        if type(reply.response)is not int or reply.response not in range(4):raise ControlError('TX_REPLY_SCHEMA')
        if reply.response:raise ControlError('TX_AXI_RESPONSE_'+str(reply.response))
        if type(reply.value)is not int or not 0<=reply.value<2**32:raise ControlError('TX_REGISTER_WORD')
        return reply.value
    def _persist(self,phase,*,check_deadline=True):
        blobs={}
        for name in ['info','bank']:
            words=self.attempt[name+'_words']
            if words:blobs[name+'_prefix.bin']=struct.pack('<'+'I'*len(words),*words)
        pin=self.sink(copy.deepcopy(dict(self.attempt,phase=phase)),blobs);checked(pin)
        if self.first_error is not None:raise ControlError(self.first_error)
        if check_deadline:self._time()
        return pin
    def _cancel_once(self):
        if self.cancel_attempt is not None:return
        self.cancel_attempt=dict(status='ATTEMPTED_RF_STOP_UNKNOWN',reply=None,error=None)
        try:
            deadline=self._now()+self.timeout_us;r=self.channels['command']('W',CANCEL,1,deadline)
            if isinstance(r,Reply):self.cancel_attempt['reply']=asdict(r)
            if not isinstance(r,Reply)or(r.kind,r.offset,r.response)!=('W',CANCEL,0):raise ControlError('TX_CANCEL_REPLY')
            if self._now()>=deadline:raise ControlError('TX_CANCEL_LATE')
            self.cancel_attempt['status']='FRONTEND_WRITE_ACCEPTED_RF_STOP_UNKNOWN'
        except Exception as e:self.cancel_attempt['error']=str(e) or type(e).__name__
    def _run(self,name,body,*,deadline_us=None):
        if self.first_error is not None:raise ControlError(self.first_error)
        if self.busy:
            self.first_error='TX_REENTRY';raise ControlError(self.first_error)
        if self.closed:raise ControlError('TX_OWNER_CLOSED')
        if self.ordinal==MAX64:raise ControlError('TX_ORDINAL_EXHAUSTED')
        self.busy=True;self.ordinal+=1;self.barrier=None
        self.attempt=dict(schema='HELIX_TX_REGISTER_ATTEMPT_V1',ordinal=self.ordinal,operation=name,nonce=self.nonce,
            started_us=None,deadline_us=None,io=[],info_words=[],info_mask=0,bank_words=[],bank_mask=0,
            status='IN_PROGRESS',error=None,write_may_have_executed=False,source_scope='SYMBOLIC_REGISTER_CALLBACK',boot_or_rf_stop_qualified=False)
        try:
            started=self._now();self.deadline=started+self.timeout_us
            if deadline_us is not None:self.deadline=min(self.deadline,deadline_us)
            self.attempt.update(started_us=started,deadline_us=self.deadline)
            self._persist('intent')
            if self._prepared_end is not None and name!='END':raise ControlError('TX_END_PENDING')
            result=body();self._time();self.attempt['status']='PASS';self.barrier=self._persist('terminal');return result
        except Exception as e:
            if self.first_error is None:self.first_error=str(e) or type(e).__name__
            self._prepared_end=None
            self._cancel_once();self.attempt.update(status='FAILED',error=self.first_error,cancel=self.cancel_attempt)
            try:
                blobs={n+'_prefix.bin':struct.pack('<'+'I'*len(self.attempt[n+'_words']),*self.attempt[n+'_words'])for n in ['info','bank']if self.attempt[n+'_words']}
                checked(self.sink(copy.deepcopy(dict(self.attempt,phase='failure')),blobs))
            except Exception as se:self.attempt['failure_sink_error']=str(se) or type(se).__name__
            raise ControlError(self.first_error)from e
        finally:self.busy=False
    def _health(self):
        state=self._io('command','R',STATE);fault=self._io('command','R',FAULTS)
        if state&~63 or state&4 or fault:raise ControlError('TX_FRONTEND_FAULT')
        self._time();return state
    def _wait(self,predicate):
        for _ in range(128):
            state=self._health()
            if predicate(state):return state
        raise ControlError('TX_POLL_LIMIT')
    def _phealth(self):
        state=self._io('profile','R',0x204);fault=self._io('profile','R',0x208)
        if state&~511 or state&256 or fault:raise ControlError('TX_PROFILE_FAULT')
        self._time();return state
    def configure(self):
        def body():
            if self.configured:raise ControlError('TX_ALREADY_CONFIGURED')
            if(self._io('profile','R',0x20c),self._io('profile','R',0x210))!=(0x31504754,1):raise ControlError('TX_PROFILE_SCHEMA')
            if self._phealth()!=0 or self._io('profile','R',0x200):raise ControlError('TX_PROFILE_ORPHAN')
            self._persist('before_profile_writes')
            self.attempt['write_may_have_executed']=True
            for offset,value in WORDS:self._io('profile','W',offset,value)
            values=[self._io('profile','R',offset)for offset,_ in WORDS];self.attempt['profile_readback']=values
            if values!=[v for _,v in WORDS]:raise ControlError('TX_PROFILE_READBACK')
            self._persist('before_seal');self.attempt['write_may_have_executed']=True;self._io('profile','W',0x200,1)
            if self._phealth()!=127:raise ControlError('TX_PROFILE_NOT_READY')
            if[self._io('profile','R',o)for o,_ in WORDS]!=values or self._phealth()!=127:raise ControlError('TX_PROFILE_POSTSEAL')
            self.configured=True;return TOKEN
        return self._run('CONFIGURE',body)
    def _cookie_stage(self,value):
        self._io('command','W',STAGE,value&0xffffffff);self._io('command','W',STAGE+4,value>>32)
    def _stage_request(self,op,*,epoch,sequence=0,key=0,profile=0):
        if not self.opened:raise ControlError('TX_NOT_OPEN')
        if self.last_cookie==MAX64:raise ControlError('TX_COOKIE_EXHAUSTED')
        self._wait(lambda s:s&1)
        if self._io('command','R',MASKS):raise ControlError('TX_DIRTY_STAGING')
        cookie=self.last_cookie+1
        words=[part for value in [cookie,self.nonce,epoch,sequence,profile]for part in [value&0xffffffff,value>>32]]+[key,op]
        self.attempt.update(cookie=cookie,epoch=epoch,opcode=op,request_words=words)
        for i,word in enumerate(words):self._io('command','W',STAGE+4*i,word)
        if self._io('command','R',MASKS)!=4095:raise ControlError('TX_INCOMPLETE_STAGING')
        self._persist('before_submit');return cookie
    def _finish_request(self,op,*,cookie,epoch,profile=0,bootstrap=False):
        self.last_cookie=cookie;self.attempt['write_may_have_executed']=True
        self._io('command','W',ACTION,SUBMIT);state=self._wait(lambda s:s&2)
        if not state&8:raise ControlError('TX_ORPHAN_BANK')
        for i in range(44):
            self.attempt['bank_words'].append(self._io('command','R',BANK+4*i));self.attempt['bank_mask']|=1<<i
        self._persist('frozen_bank_before_release',check_deadline=False)
        bank=Bank(tuple(self.attempt['bank_words']));disposition=bank.verify(cookie=cookie,nonce=self.nonce,epoch=epoch,operation=op,transport_fault=False,profile=profile if op in [1,2]else None,context_epoch=self.epoch or None)
        self.attempt['disposition']=disposition
        if op!=3 and (not bank.healthy or disposition=='FAULT_SNAPSHOT'):raise ControlError('TX_RF_FAULT_BANK')
        if bootstrap and (not bank.epoch or bank.nonce or bank.flags&2 or bank.stages!=(0,0,0,0,0,0)or bank.u64(40)!=TOKEN or not bank.flags&1024):raise ControlError('TX_BOOTSTRAP_NOT_FRESH')
        self._time();self._health()
        self._persist('validated_bank_before_release');self._cookie_stage(cookie);self._io('command','W',ACTION,RELEASE)
        self._wait(lambda s:not s&10)
        if self._io('command','R',MASKS):raise ControlError('TX_RELEASE_STAGING')
        return bank
    def _transact(self,op,*,epoch,sequence=0,key=0,profile=0,bootstrap=False):
        cookie=self._stage_request(op,epoch=epoch,sequence=sequence,key=key,profile=profile)
        return self._finish_request(op,cookie=cookie,epoch=epoch,profile=profile,bootstrap=bootstrap)
    def open(self):
        def body():
            if not self.configured or self.opened:raise ControlError('TX_OPEN_STATE')
            if(self._io('command','R',ID),self._io('command','R',VER))!=(0x31524354,0x10000):raise ControlError('TX_REGISTER_SCHEMA')
            state=self._wait(lambda s:s&1)
            if state&26 or self._io('command','R',MASKS):raise ControlError('TX_ORPHAN_FRONTEND')
            self._io('command','W',ACTION,INFO_LATCH)
            if not self._health()&16:raise ControlError('TX_INFO_NOT_HELD')
            for i in range(16):self.attempt['info_words'].append(self._io('command','R',INFO+4*i));self.attempt['info_mask']|=1<<i
            w=self.attempt['info_words'];u64=lambda i:w[i]|w[i+1]<<32
            if w[:2]!=[0x31494354,0x10010]or w[3]or w[2]&~63 or w[2]&30 or w[12:]!=[0,44,0,0]:raise ControlError('TX_INFO_SCHEMA_OR_ORPHAN')
            if u64(6)or u64(8)or not u64(4)or not u64(10):raise ControlError('TX_INFO_LIFETIME')
            self._persist('frozen_info_before_release');self._cookie_stage(u64(4));self._io('command','W',ACTION,INFO_RELEASE)
            self._wait(lambda s:not s&16)
            self.info_generation=u64(4);self.bus_epoch=u64(10);self.opened=True
            bank=self._transact(4,epoch=0,bootstrap=True)
            self.epoch=bank.epoch;return bank
        return self._run('OPEN',body)
    def arm(self):
        def body():
            if self.arm_issued or self._phealth()!=127:raise ControlError('TX_ARM_STATE')
            self.arm_issued=True;return self._transact(1,epoch=self.epoch,key=0x54434331,profile=TOKEN)
        return self._run('ARM',body)
    def snapshot(self):return self._run('SNAPSHOT',lambda:self._transact(4,epoch=self.epoch))
    def _end_state(self,sequence):
        if not self.arm_issued or self.ended or type(sequence)is not int or not 0<=sequence<=MAX64:raise ControlError('TX_END_STATE')
    def prepare_end(self,sequence):
        """Stage one future END without submitting it or claiming an RF effect.

        The same owner must call end(sequence) after real final admission.
        Its original absolute deadline covers staging, the intervening data
        and bank/release; other TCC operations poison the lifetime. There is
        no background deadline timer or recoverable adoption of this object.
        """
        def body():
            self._end_state(sequence)
            if self.ordinal==MAX64:raise ControlError('TX_ORDINAL_EXHAUSTED')
            cookie=self._stage_request(2,epoch=self.epoch,sequence=sequence,profile=TOKEN)
            self._prepared_end=dict(cookie=cookie,nonce=self.nonce,epoch=self.epoch,sequence=sequence,
                profile=TOKEN,bus_epoch=self.bus_epoch,ordinal=self.ordinal,deadline_us=self.deadline,
                request_words=tuple(self.attempt['request_words']))
            self.attempt.update(prepared_end=copy.deepcopy(self._prepared_end),disposition='END_STAGED_NOT_SUBMITTED')
            return cookie
        cookie=self._run('PREPARE_END',body)
        self._prepared_end['barrier']=self.barrier
        return cookie
    def end(self,sequence):
        prepared=self._prepared_end
        def body():
            self._end_state(sequence)
            if prepared is None:result=self._transact(2,epoch=self.epoch,sequence=sequence,profile=TOKEN)
            else:
                if not self.opened or not self.configured or any(type(v)is not int for v in [self.nonce,self.epoch,self.last_cookie,self.bus_epoch])or\
                   (self.nonce,self.epoch,self.last_cookie+1,self.bus_epoch,self.ordinal-1,sequence,TOKEN)!=\
                   (prepared['nonce'],prepared['epoch'],prepared['cookie'],prepared['bus_epoch'],prepared['ordinal'],prepared['sequence'],prepared['profile']):
                    raise ControlError('TX_END_PREPARED_BINDING')
                checked(prepared['barrier'])
                self.attempt.update(cookie=prepared['cookie'],epoch=prepared['epoch'],opcode=2,
                    request_words=list(prepared['request_words']),prepared_end=copy.deepcopy(prepared))
                self._persist('before_submit')
                result=self._finish_request(2,cookie=prepared['cookie'],epoch=prepared['epoch'],profile=prepared['profile'])
                self._prepared_end=None
            self.ended=True;return result
        return self._run('END',body,deadline_us=prepared['deadline_us']if prepared is not None else None)
    def fence(self):
        def body():
            if not self.arm_issued:raise ControlError('TX_FENCE_STATE')
            result=self._transact(3,epoch=self.epoch);self.closed=True;return result
        return self._run('INGRESS_FENCE_RF_STOP_UNKNOWN',body)
