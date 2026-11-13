"""RXS1 frozen RF/UDP status. Identity reservation is not RF qualification."""
from dataclasses import dataclass
import hashlib
import struct
from .rxm1 import MAX64

BOUND,PREPARED,RUNNING,DRAINING,RF_QUIET,UDP_QUIET,FATAL,START_ACK,STOP_ACK,LOCAL_SAMPLES=(1<<i for i in range(10))
PREPARE,START,STOP,SNAPSHOT=1,2,3,4
MAX_GRIDS=MAX64//12


class RxsError(ValueError):pass


@dataclass(frozen=True)
class Status:
    flags:int
    nonce:int
    epoch:int
    cookie:int
    first_sequence:int
    issued_sequence:int
    grid_starts:int
    grid_sent:int
    source_packets:int
    udp_packets:int
    egress_packets:int
    faults:tuple[int,int,int,int,int]
    operation:int
    ticket_cookie:int
    sha256:str

    @classmethod
    def decode(cls,content):
        if type(content) is not bytes or len(content)!=128:raise RxsError('EXACT_128_BYTE_RXS1_BANK_REQUIRED')
        words=struct.unpack('<32I',content)
        if words[:3]!=(0x31535852,1,32) or words[3]&~1023 or words[29] not in range(1,5):raise RxsError('UNSUPPORTED_RXS1_SCHEMA')
        u64=lambda i:words[i]|words[i+1]<<32
        return cls(words[3],*[u64(i) for i in range(4,24,2)],tuple(words[24:29]),words[29],u64(30),hashlib.sha256(content).hexdigest())

    def healthy(self,*,command_fault=False):
        # Fault wins over stale cookies, reset changes and apparent completion.
        if command_fault:raise RxsError('CONTROL_COMMAND_FAULT')
        if self.flags&FATAL or any(self.faults):raise RxsError('RX_STATUS_FAULT')
        if not self.flags&BOUND or not self.nonce or not self.epoch or not self.cookie:raise RxsError('UNBOUND_RX_STATUS')
        if self.grid_sent>self.grid_starts or self.grid_starts>MAX_GRIDS:raise RxsError('RF_COUNTER_ORDER_OR_EXHAUSTION')
        return self

    def require_quiescent(self):
        self.healthy()
        if self.flags&(RF_QUIET|UDP_QUIET)!=(RF_QUIET|UDP_QUIET) or self.flags&(RUNNING|DRAINING|LOCAL_SAMPLES):raise RxsError('QUIESCENT_FENCE_REQUIRED')
        if self.grid_starts!=self.grid_sent or self.source_packets!=12*self.grid_sent or self.udp_packets!=self.source_packets or self.egress_packets!=self.source_packets:
            raise RxsError('UNDRAINED_RX_PATH')
        return self


@dataclass(frozen=True)
class Binding:
    nonce:int
    epoch:int
    first_sequence:int
    prepare_cookie:int
    start_cookie:int
    prepare_sha256:str
    start_sha256:str
    source_kind:str

    @classmethod
    def from_banks(cls,prepare_content,start_content,*,expected_nonce,prepare_cookie,start_cookie,source_kind,command_fault):
        if type(command_fault) is not bool:raise RxsError('CONTROL_FAULT_OBSERVATION_REQUIRED')
        if command_fault:raise RxsError('CONTROL_COMMAND_FAULT')
        if source_kind not in ['RTL_COMPONENT_SIMULATION','LIVE_FPGA_UNQUALIFIED','SAVED_FPGA_BANKS_UNQUALIFIED']:raise RxsError('EXPLICIT_SOURCE_KIND_REQUIRED')
        for value in [expected_nonce,prepare_cookie,start_cookie]:
            if type(value) is not int or not 1<=value<=MAX64:raise RxsError('EXPLICIT_EXPECTED_IDENTITY_REQUIRED')
        p=Status.decode(prepare_content).healthy();s=Status.decode(start_content).healthy()
        p.require_quiescent()
        if p.grid_starts==MAX_GRIDS:raise RxsError('PREPARE_COUNTER_EXHAUSTED')
        if p.operation!=PREPARE or not p.flags&PREPARED or p.cookie!=prepare_cookie or p.ticket_cookie!=prepare_cookie:raise RxsError('WRONG_PREPARE_TICKET')
        if p.nonce!=expected_nonce or p.issued_sequence==MAX64 or p.first_sequence!=p.issued_sequence+1:raise RxsError('PREPARE_IDENTITY_OR_SEQUENCE')
        if s.operation!=START or s.flags&(RUNNING|START_ACK)!=(RUNNING|START_ACK) or s.flags&(PREPARED|DRAINING):raise RxsError('START_ACK_REQUIRED')
        if s.cookie!=start_cookie or start_cookie<=prepare_cookie or s.ticket_cookie!=prepare_cookie:raise RxsError('STALE_OR_WRONG_START_COOKIE')
        if (s.nonce,s.epoch,s.first_sequence)!=(p.nonce,p.epoch,p.first_sequence):raise RxsError('RESERVED_RX_IDENTITY_CHANGED')
        if any(a<b for a,b in zip((s.issued_sequence,s.grid_starts,s.grid_sent,s.source_packets,s.udp_packets,s.egress_packets),
                                (p.issued_sequence,p.grid_starts,p.grid_sent,p.source_packets,p.udp_packets,p.egress_packets))):raise RxsError('RX_COUNTER_REGRESSED')
        return cls(p.nonce,p.epoch,p.first_sequence,prepare_cookie,start_cookie,p.sha256,s.sha256,source_kind)

    def qualification(self):
        return dict(source_kind=self.source_kind,physical_transport_qualified=False,rf_time_qualified=False,
                    phase_coherence_qualified=False,tx_association='UNKNOWN',boot_identity='UNKNOWN')
