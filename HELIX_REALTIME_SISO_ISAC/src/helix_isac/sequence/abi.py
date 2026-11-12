"""ISQ1 frozen TX snapshot. Fabric cycles are not RF sample timestamps."""
from dataclasses import dataclass
import struct

MAGIC=0x49535131
LAYOUT=0x00010020
WORDS=32
MAX64=(1<<64)-1
CAPABILITIES=0xF  # TX sequences, reset epoch, fabric cycles, retained fault epoch.
FAULT_MASK=0x7F


class SequenceError(ValueError):pass


@dataclass(frozen=True)
class Snapshot:
    flags:int
    faults:int
    instance_nonce:int
    epoch:int
    cookie:int
    fabric_cycles:int
    counters:tuple[int,int,int,int]
    p3_status:int
    last_fault_epoch:int
    last_fault_mask:int
    lifetime_faults:int

    @classmethod
    def decode(cls,content:bytes):
        if not isinstance(content,bytes) or len(content)!=WORDS*4:raise SequenceError('exact 128-byte frozen bank required')
        w=struct.unpack('<32I',content)
        if (w[0],w[1],w[21],w[22])!=(MAGIC,LAYOUT,CAPABILITIES,1) or w[23] or any(w[28:]):
            raise SequenceError('unsupported TX snapshot schema/capabilities/domain/reserved words')
        if w[2]&~0xF or any(w[i]&~FAULT_MASK for i in [3,26,27]) or w[20]>>24!=0xD3:
            raise SequenceError('unsupported flags/faults/P3 interface signature; signature is not BOOT identity')
        if bool(w[2]&4)!=bool(w[20]&(1<<17)) or bool(w[2]&8)!=bool(w[20]&(1<<16)):
            raise SequenceError('P3 busy/permit flags disagree')
        def u64(i):return w[i]|(w[i+1]<<32)
        return cls(w[2],w[3],u64(4),u64(6),u64(8),u64(10),tuple(u64(i) for i in [12,14,16,18]),w[20],u64(24),w[26],w[27])


class SequenceGuard:
    """Offline evidence state machine; never sends a command or replaces P3 gate.

    An epoch change stops this guard. Re-establishing a campaign requires a new
    owner and separately authorized hardware recovery, not resetting this object.
    """
    def __init__(self,instance_nonce):
        if type(instance_nonce) is not int or not 0<instance_nonce<=MAX64:raise SequenceError('nonzero instance nonce required')
        self.instance_nonce=instance_nonce;self.epoch=None;self.cookie=0;self.cycles=None
        self.done=0;self.last=(0,0,0,0);self.phase='NEW';self.first_error=None

    def fail(self,reason):
        if self.first_error is None:self.first_error=reason
        self.phase='FAILED';raise SequenceError(self.first_error)

    def inspect(self,content,expected_cookie,command_fault=False):
        if self.first_error:self.fail(self.first_error)
        if command_fault:self.fail('SNAPSHOT_COMMAND_FAULT')
        try:s=Snapshot.decode(content)
        except SequenceError as error:self.fail(str(error))
        # Fault wins over stale cookie, changed epoch, timeout and apparent done.
        if s.faults or s.lifetime_faults or s.p3_status&0xFC0000 or s.last_fault_epoch==s.epoch and s.last_fault_mask:
            self.fail('TX_OBSERVATION_FAULT')
        if type(expected_cookie) is not int or not 0<expected_cookie<=MAX64 or s.cookie!=expected_cookie or s.cookie<=self.cookie:
            self.fail('STALE_OR_WRONG_REQUEST_COOKIE')
        if s.instance_nonce!=self.instance_nonce or s.flags&3!=3 or not s.epoch:self.fail('UNBOUND_INSTANCE_OR_RESET_ACTIVE')
        if self.epoch is not None and s.epoch!=self.epoch:self.fail('RESET_EPOCH_CHANGED')
        if self.cycles is not None and s.fabric_cycles<=self.cycles:self.fail('FABRIC_CLOCK_NOT_ADVANCING')
        c,r,b,d=s.counters
        if not c>=r>=b>=d or c-d>1 or any(a<z for a,z in zip(s.counters,self.last)):
            self.fail('SEQUENCE_ORDER_SKIP_OR_REGRESSION')
        if s.p3_status&0xFFFF!=sum((value&15)<<shift for value,shift in zip(s.counters,[12,8,4,0])):
            self.fail('WIDE_SEQUENCE_DIFFERS_FROM_P3_LOW_BITS')
        return s

    def remember(self,s):
        self.epoch=s.epoch;self.cookie=s.cookie;self.cycles=s.fabric_cycles;self.last=s.counters

    def establish(self,content,cookie,*,command_fault=False):
        if self.phase!='NEW':self.fail('BASELINE_ALREADY_ESTABLISHED')
        s=self.inspect(content,cookie,command_fault)
        if s.counters!=(0,0,0,0) or s.flags&12:self.fail('DISARMED_ZERO_BASELINE_REQUIRED')
        self.remember(s);self.phase='DISARMED';return s

    def arm(self,content,cookie,*,command_fault=False):
        s=self.inspect(content,cookie,command_fault)
        if self.phase!='DISARMED' or s.counters!=(0,0,0,0) or s.flags&12!=8:self.fail('ARMED_ZERO_BASELINE_REQUIRED')
        self.remember(s);self.phase='ARMED';return s

    def reserve(self):
        if self.first_error:self.fail(self.first_error)
        if self.phase!='ARMED' or self.done==MAX64:self.fail('RESERVATION_PENDING_OR_SEQUENCE_EXHAUSTED')
        self.phase='PENDING';return (self.instance_nonce,self.epoch,self.done+1)

    def observe(self,content,cookie,*,command_fault=False):
        s=self.inspect(content,cookie,command_fault)
        if self.phase!='PENDING' or not s.flags&8:self.fail('RESERVATION_OR_PERMIT_MISSING')
        target=self.done+1
        if any(v<self.done or v>target for v in s.counters):self.fail('UNRESERVED_OR_SKIPPED_SEQUENCE')
        complete=s.counters==(target,)*4 and not s.flags&4
        self.remember(s)
        if complete:self.done=target;self.phase='ARMED'
        return 'COMPLETE' if complete else 'PENDING'
