"""Isolated RXM1 candidate; no sockets, legacy auto-detection or RF-time inference."""
from dataclasses import dataclass, field, asdict
import hashlib
import itertools
import struct

MAX64=(1<<64)-1
GRID_BYTES=1740*14*4
PAYLOAD_BYTES=8192
PACKETS=(GRID_BYTES+PAYLOAD_BYTES-1)//PAYLOAD_BYTES
HEADER=struct.Struct('<4sHHII9Q4I4H2IQ')
assert HEADER.size==128
TICK,SYNC,CFO,CPE,NCO=1,2,4,8,16


class RxmError(ValueError):pass


def uint(value,bits,name,nonzero=False):
    if type(value) is not int or not int(nonzero)<=value<(1<<bits):
        raise RxmError('INVALID_'+name.upper())


@dataclass(frozen=True)
class Context:
    nonce:int
    epoch:int
    sequence:int
    flags:int=0
    tick:int=0
    sync_epoch:int=0
    cfo_epoch:int=0
    cpe_epoch:int=0
    nco_epoch:int=0
    clock_epoch:int=0
    tick_hz_num:int=0
    tick_hz_den:int=0
    tick_domain:int=0
    faults:int=0

    def validate(self):
        for name in ['nonce','epoch','sequence']:uint(getattr(self,name),64,name,True)
        for name in ['tick','sync_epoch','cfo_epoch','cpe_epoch','nco_epoch','clock_epoch']:uint(getattr(self,name),64,name)
        for name in ['flags','tick_hz_num','tick_hz_den','tick_domain','faults']:uint(getattr(self,name),32,name)
        if self.flags&~31:raise RxmError('UNSUPPORTED_FLAGS')
        if self.flags&TICK:
            if not self.clock_epoch or not self.tick_hz_num or not self.tick_hz_den or self.tick_domain!=1:
                raise RxmError('INCOMPLETE_TICK_ASSERTION')
        elif any([self.tick,self.clock_epoch,self.tick_hz_num,self.tick_hz_den,self.tick_domain]):
            raise RxmError('UNFLAGGED_TICK_FIELDS')
        for flag,name in [(SYNC,'sync_epoch'),(CFO,'cfo_epoch'),(CPE,'cpe_epoch'),(NCO,'nco_epoch')]:
            if bool(self.flags&flag)!=bool(getattr(self,name)):raise RxmError('EPOCH_VALIDITY_DISAGREES')
        return self

    def timing_assertions(self):
        """Producer assertions alone never constitute reviewed timing/phase qualification."""
        self.validate()
        return dict(rf_ticks=self.tick if self.flags&TICK else None,
                    tick_hz_num=self.tick_hz_num if self.flags&TICK else None,
                    tick_hz_den=self.tick_hz_den if self.flags&TICK else None,
                    clock_epoch=self.clock_epoch if self.flags&TICK else None,
                    **{name:getattr(self,name) if self.flags&flag else None for flag,name in
                       [(SYNC,'sync_epoch'),(CFO,'cfo_epoch'),(CPE,'cpe_epoch'),(NCO,'nco_epoch')]},
                    physical_time_qualified=False,phase_coherence_qualified=False,tx_association='UNKNOWN')


@dataclass(frozen=True)
class Packet:
    context:Context
    index:int
    payload:bytes

    def encode(self):
        c=self.context.validate();uint(self.index,16,'packet_index')
        if self.index>=PACKETS:raise RxmError('PACKET_INDEX_RANGE')
        offset=self.index*PAYLOAD_BYTES
        if type(self.payload) is not bytes or len(self.payload)!=min(PAYLOAD_BYTES,GRID_BYTES-offset):
            raise RxmError('PAYLOAD_LENGTH')
        return HEADER.pack(b'HRX1',1,128,c.flags,1,c.nonce,c.epoch,c.sequence,c.tick,
            c.sync_epoch,c.cfo_epoch,c.cpe_epoch,c.nco_epoch,c.clock_epoch,c.tick_hz_num,c.tick_hz_den,
            GRID_BYTES,offset,len(self.payload),self.index,PACKETS,1,c.tick_domain,c.faults,0)+self.payload

    @classmethod
    def decode(cls,wire):
        if type(wire) is not bytes or not 128<=len(wire)<=128+PAYLOAD_BYTES:raise RxmError('DATAGRAM_LENGTH')
        w=HEADER.unpack_from(wire)
        if w[:3]!=(b'HRX1',1,128) or w[4]!=1 or w[21]!=1 or w[24]:raise RxmError('UNSUPPORTED_RXM1_SCHEMA')
        c=Context(nonce=w[5],epoch=w[6],sequence=w[7],flags=w[3],tick=w[8],sync_epoch=w[9],
            cfo_epoch=w[10],cpe_epoch=w[11],nco_epoch=w[12],clock_epoch=w[13],tick_hz_num=w[14],
            tick_hz_den=w[15],tick_domain=w[22],faults=w[23]).validate()
        if w[16]!=GRID_BYTES or w[20]!=PACKETS or w[19]>=PACKETS or w[17]!=w[19]*PAYLOAD_BYTES:
            raise RxmError('FRAGMENT_GEOMETRY')
        if w[18]!=min(PAYLOAD_BYTES,GRID_BYTES-w[17]) or len(wire)!=128+w[18]:raise RxmError('PAYLOAD_LENGTH')
        return cls(c,w[19],wire[128:])


def packetize(raw,context):
    if type(raw) is not bytes or len(raw)!=GRID_BYTES:raise RxmError('EXACT_RX72X_GRID_REQUIRED')
    return [Packet(context,i,raw[i*PAYLOAD_BYTES:(i+1)*PAYLOAD_BYTES]).encode() for i in range(PACKETS)]


@dataclass(frozen=True)
class Event:
    status:str
    sequence:int
    context:Context|None=None
    raw:bytes|None=None
    received_mask:int=0
    missing_packets:tuple=()
    partial_packets:tuple=()
    reason:str=''

    @property
    def raw_sha256(self):return hashlib.sha256(self.raw).hexdigest() if self.raw is not None else None


@dataclass
class _Slot:
    first_host_us:int
    context:Context|None=None
    packets:dict=field(default_factory=dict)

    @property
    def mask(self):return sum(1<<i for i in self.packets)


class Assembler:
    """Single actor, <=4 grids retained; ordered output, explicit gaps, no retry.

    Host microseconds bound memory residence only. They are never RF timestamps.
    New nonce/epoch requires a new explicitly bound owner. Errors retain buffers.
    """
    def __init__(self,nonce,epoch,*,first_sequence,window=4,timeout_us=100000):
        for name,value in [('nonce',nonce),('epoch',epoch),('first_sequence',first_sequence)]:uint(value,64,name,True)
        if type(window) is not int or not 1<=window<=4:raise RxmError('WINDOW_LIMIT')
        if type(timeout_us) is not int or not 1<=timeout_us<=1000000:raise RxmError('TIMEOUT_LIMIT')
        self.nonce=nonce;self.epoch=epoch;self.base=first_sequence;self.window=window;self.timeout_us=timeout_us
        self._slots={};self._last_us=None;self.first_error=None;self.closed=False
        self.peak_retained_bytes=0
        self.counts={key:0 for key in ['datagrams','complete_grids','partial_gaps','unobserved_grids','duplicates','stale_unverified']}

    @property
    def retained_bytes(self):return sum(len(b) for s in self._slots.values() for b in s.packets.values())

    def snapshot(self):
        return tuple(dict(sequence=seq,context=asdict(s.context) if s.context else None,
                          first_host_us=s.first_host_us,received_mask=s.mask,packets=tuple(sorted(s.packets.items())))
                     for seq,s in sorted(self._slots.items()))

    def _count(self,name):
        if self.counts[name]==MAX64:raise RxmError('COUNTER_EXHAUSTED')
        self.counts[name]+=1

    def _start(self,now):
        if self.first_error:raise RxmError(self.first_error)
        if self.closed:raise RxmError('ASSEMBLER_CLOSED')
        uint(now,64,'host_monotonic_us')
        if self._last_us is not None and now<self._last_us:raise RxmError('HOST_CLOCK_REGRESSED')
        self._last_us=now

    def _advance(self,now,closing=False):
        events=[];increments={}
        for sequence in range(self.base,self.base+self.window):
            if sequence not in self._slots:break
            s=self._slots[sequence]
            if len(s.packets)==PACKETS:
                raw=b''.join(s.packets[i] for i in range(PACKETS));counter='complete_grids'
                events.append(Event('COMPLETE',sequence,s.context,raw,s.mask))
            elif closing or now-s.first_host_us>=self.timeout_us:
                status='PARTIAL_GRID_GAP' if s.packets else 'GRID_NOT_OBSERVED'
                counter='partial_gaps' if s.packets else 'unobserved_grids'
                events.append(Event(status,sequence,s.context,received_mask=s.mask,
                    missing_packets=tuple(i for i in range(PACKETS) if i not in s.packets) if s.packets else (),
                    partial_packets=tuple(sorted(s.packets.items())),reason='EXPLICIT_CLOSE' if closing else 'HOST_ASSEMBLY_DEADLINE'))
            else:break
            increments[counter]=increments.get(counter,0)+1
        # Validate the whole bounded batch before retiring any payload. A late
        # counter error must not erase earlier events in this same return batch.
        if any(self.counts[key]+value>MAX64 for key,value in increments.items()):raise RxmError('COUNTER_EXHAUSTED')
        for key,value in increments.items():self.counts[key]+=value
        for event in events:del self._slots[event.sequence]
        self.base+=len(events)
        return events

    def _run(self,action):
        if self.first_error:raise RxmError(self.first_error)
        try:return action()
        except RxmError as error:
            if self.first_error is None:self.first_error=str(error)
            raise RxmError(self.first_error) from error

    def feed(self,wire,now_us):
        def action():
            self._start(now_us);p=Packet.decode(wire);c=p.context
            if (c.nonce,c.epoch)!=(self.nonce,self.epoch):raise RxmError('RX_INSTANCE_OR_EPOCH_CHANGED')
            if c.faults:raise RxmError('RX_OBSERVATION_FAULT')
            if self.base>MAX64:raise RxmError('SEQUENCE_EXHAUSTED')
            # Retired bytes are deliberately unavailable; a stale packet cannot
            # be asserted equal to a previously emitted payload.
            if c.sequence<self.base:
                self._count('datagrams');self._count('stale_unverified')
                return [Event('STALE_UNVERIFIED',c.sequence,reason='RETIRED_PAYLOAD_NOT_RETAINED')]
            if c.sequence>=self.base+self.window:raise RxmError('REORDER_WINDOW_EXCEEDED')
            # Caller must collect expire() events before a late feed. Do not
            # mutate/drop a gap event in a feed that subsequently fails.
            if any(now_us-s.first_host_us>=self.timeout_us for s in self._slots.values()):
                raise RxmError('EXPIRE_REQUIRED_BEFORE_FEED')
            for seq in range(self.base,c.sequence+1):self._slots.setdefault(seq,_Slot(now_us))
            s=self._slots[c.sequence]
            if s.context is not None and s.context!=c:raise RxmError('GRID_CONTEXT_CHANGED')
            if p.index in s.packets:
                if s.packets[p.index]!=p.payload:raise RxmError('CONFLICTING_DUPLICATE')
                self._count('datagrams');self._count('duplicates')
                return [Event('DUPLICATE',c.sequence,c,received_mask=s.mask)]
            s.context=c;s.packets[p.index]=p.payload;self._count('datagrams')
            self.peak_retained_bytes=max(self.peak_retained_bytes,self.retained_bytes)
            return self._advance(now_us)
        return self._run(action)

    def expire(self,now_us):
        def action():self._start(now_us);return self._advance(now_us)
        return self._run(action)

    def close(self,now_us):
        def action():
            self._start(now_us);events=self._advance(now_us,True);self.closed=True;return events
        return self._run(action)


def legacy_shape_assessment(lengths):
    expected=[PAYLOAD_BYTES]*(PACKETS-1)+[GRID_BYTES-PAYLOAD_BYTES*(PACKETS-1)]
    return dict(shape_complete=list(itertools.islice(lengths,PACKETS+1))==expected,wire_grid_identity='UNKNOWN',
                wire_packet_order='UNKNOWN',packet_loss=None,rf_ticks=None,phase_epoch=None)
