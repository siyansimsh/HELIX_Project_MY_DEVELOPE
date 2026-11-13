"""Bounded single-actor RXM1 UDP receive owner. Never sends/control-arms RF."""
from collections import deque
from dataclasses import dataclass
import hashlib
import ipaddress
import itertools
import socket
import struct
import sys
import time
from .rxm1 import Assembler,Packet,RxmError,MAX64
from .rxs1 import Binding,Status,RxsError,STOP,SNAPSHOT

MAX_WIRE=8320
EVENT_LIMIT=8
# Linux UAPI asm-generic/socket.h. Python 3.10 on this Host omits this name.
RXQ_OVFL=getattr(socket,'SO_RXQ_OVFL',40 if sys.platform.startswith('linux') else None)


class ReceiverError(ValueError):pass


@dataclass
class PreparedSocket:
    sock:object
    metadata:dict


def open_udp(bind_ip,bind_port=0,*,receive_buffer_bytes=1024*1024):
    address=str(ipaddress.IPv4Address(bind_ip))
    if type(bind_port) is not int or not 0<=bind_port<=65535:raise ReceiverError('INVALID_BIND_PORT')
    if type(receive_buffer_bytes) is not int or not 16384<=receive_buffer_bytes<=4*1024*1024:raise ReceiverError('SOCKET_BUFFER_LIMIT')
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        sock.setblocking(False);sock.set_inheritable(False)
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,receive_buffer_bytes)
        enabled=False;error=None
        if RXQ_OVFL is not None:
            try:sock.setsockopt(socket.SOL_SOCKET,RXQ_OVFL,1);enabled=True
            except OSError as exc:error=str(exc)
        sock.bind((address,bind_port))
        metadata=dict(local_endpoint=sock.getsockname(),requested_receive_buffer_bytes=receive_buffer_bytes,
            actual_receive_buffer_bytes=sock.getsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF),nonblocking=True,inheritable=False,
            overflow_reporting_enabled=enabled,overflow_option=RXQ_OVFL,overflow_setup_error=error)
        return PreparedSocket(sock,metadata)
    except BaseException:sock.close();raise


@dataclass(frozen=True)
class Pending:
    identifier:int
    event:object


class Receiver:
    """Call poll, persist peeked events, then acknowledge their exact ID prefix.

    Stop closes the Host socket only. The caller must separately stop the source
    and reconcile its RXS1 status. No epoch adoption, socket retry or resending.
    """
    def __init__(self,prepared,peer,binding,*,timeout_us=100000,clock=None):
        if not isinstance(binding,Binding):raise ReceiverError('VALIDATED_RXS1_BINDING_REQUIRED')
        if len(peer)!=2 or type(peer[1]) is not int or not 1<=peer[1]<=65535:raise ReceiverError('EXPLICIT_PEER_REQUIRED')
        self.peer=(str(ipaddress.IPv4Address(peer[0])),peer[1]);self.binding=binding
        self.prepared=prepared;self.sock=prepared.sock
        self.clock=clock or (lambda:time.monotonic_ns()//1000)
        self.assembler=Assembler(binding.nonce,binding.epoch,first_sequence=binding.first_sequence,timeout_us=timeout_us)
        self.pending=deque();self.log=deque(maxlen=256);self.buffer=bytearray(MAX_WIRE)
        self.first_error=None;self.stopped=False;self.finalized=False;self.last_rejected=None;self.last_status=None
        self.next_identifier=1;self.wire_datagrams=0;self.wire_bytes=0;self.acknowledged_events=0
        self.peak_pending=0;self.peak_pending_raw_bytes=0;self.peak_pending_payload_bytes=0;self.last_overflow=0
        self.last_status_cookie=binding.start_cookie;self.stop_status=None;self.unobserved_tail=None

    def fail(self,reason,*,rejected=None):
        if self.first_error is None:
            self.first_error=str(reason)
            if rejected is not None:self.last_rejected=rejected
        self.stop();raise ReceiverError(self.first_error)

    def stop(self):
        if not self.stopped:self.sock.close();self.stopped=True

    def reserve_event_budget(self):
        # Assembler may return four retirements at once. Reserve before it can
        # mutate state; near exhaustion no packet is consumed or event erased.
        if self.next_identifier>MAX64-3:self.fail('EVENT_IDENTIFIER_EXHAUSTED')

    def append_events(self,events):
        if len(self.pending)+len(events)>EVENT_LIMIT:self.fail('PENDING_EVENT_CONTRACT')
        for event in events:
            self.pending.append(Pending(self.next_identifier,event));self.next_identifier+=1
        self.peak_pending=max(self.peak_pending,len(self.pending))
        self.peak_pending_raw_bytes=max(self.peak_pending_raw_bytes,sum(len(x.event.raw or b'') for x in self.pending))
        self.peak_pending_payload_bytes=max(self.peak_pending_payload_bytes,sum(len(x.event.raw or b'')+sum(len(data) for _,data in x.event.partial_packets) for x in self.pending))

    def poll(self,*,max_datagrams=64,now_us=None):
        if self.first_error:raise ReceiverError(self.first_error)
        if self.stopped:return 0
        if type(max_datagrams) is not int or not 1<=max_datagrams<=64:self.fail('POLL_BUDGET_LIMIT')
        consumed=0
        while consumed<max_datagrams and len(self.pending)<4:
            self.reserve_event_budget()
            now=self.clock() if now_us is None else now_us
            try:self.append_events(self.assembler.expire(now))
            except RxmError as error:self.fail(error)
            if len(self.pending)>=4:break
            self.reserve_event_budget()
            if self.wire_datagrams==MAX64 or self.wire_bytes>MAX64-65535:self.fail('WIRE_COUNTER_EXHAUSTED')
            try:
                size,ancillary,flags,address=self.sock.recvmsg_into([self.buffer],socket.CMSG_SPACE(4),socket.MSG_DONTWAIT|socket.MSG_TRUNC)
            except BlockingIOError:break
            except OSError as error:self.fail('SOCKET_ERROR_'+str(error.errno))
            consumed+=1;self.wire_datagrams+=1;self.wire_bytes+=size
            content=bytes(self.buffer[:min(size,MAX_WIRE)])
            row=dict(source=tuple(address[:2]),wire_bytes=size,captured_bytes=len(content),flags=flags,
                captured_sha256=hashlib.sha256(content).hexdigest(),host_monotonic_us=now,result='UNVALIDATED')
            self.log.append(row)
            def reject(reason):
                row['result']=str(reason);self.fail(reason,rejected=content)
            if tuple(address[:2])!=self.peer:reject('UNEXPECTED_PEER')
            if flags&socket.MSG_CTRUNC:reject('ANCILLARY_TRUNCATED')
            for level,kind,data in ancillary:
                if level==socket.SOL_SOCKET and kind==RXQ_OVFL:
                    if len(data)!=4:reject('INVALID_RXQ_OVERFLOW_CMSG')
                    overflow=struct.unpack('=I',data)[0];row['rxq_overflow']=overflow
                    if overflow!=self.last_overflow:reject('KERNEL_RX_QUEUE_OVERFLOW')
                    self.last_overflow=overflow
            if size>MAX_WIRE or flags&socket.MSG_TRUNC:reject('TRUNCATED_DATAGRAM')
            try:
                packet=Packet.decode(content)
                row.update(nonce=packet.context.nonce,epoch=packet.context.epoch,sequence=packet.context.sequence,packet_index=packet.index)
                if self.stop_status and packet.context.sequence>self.stop_status.issued_sequence:reject('DATA_EXCEEDS_SOURCE_STOP')
                events=self.assembler.feed(content,now);self.append_events(events)
                row['result']=','.join(e.status for e in events) or 'ACCEPTED_FRAGMENT'
            except RxmError as error:reject(error)
        return consumed

    def peek(self):return tuple(self.pending)

    def acknowledge(self,identifiers):
        try:ids=tuple(itertools.islice(iter(identifiers),EVENT_LIMIT+1))
        except TypeError:self.fail('ACK_IDENTIFIERS_REQUIRED')
        if len(ids)>EVENT_LIMIT:self.fail('ACK_BATCH_LIMIT')
        if not ids or any(type(x) is not int for x in ids) or len(ids)>len(self.pending) or ids!=tuple(x.identifier for x in list(self.pending)[:len(ids)]):
            self.fail('ACKNOWLEDGEMENT_PREFIX_MISMATCH')
        if self.acknowledged_events>MAX64-len(ids):self.fail('ACK_COUNTER_EXHAUSTED')
        for _ in ids:self.pending.popleft()
        self.acknowledged_events+=len(ids)

    def observe_status(self,content,*,expected_cookie,command_fault):
        self.last_status=content
        try:
            if type(command_fault) is not bool:raise RxsError('CONTROL_FAULT_OBSERVATION_REQUIRED')
            status=Status.decode(content).healthy(command_fault=command_fault)
            if status.cookie!=expected_cookie or status.cookie<=self.last_status_cookie:raise RxsError('STALE_STATUS_COOKIE')
            if (status.nonce,status.epoch,status.first_sequence,status.ticket_cookie)!=(self.binding.nonce,self.binding.epoch,self.binding.first_sequence,self.binding.prepare_cookie):
                raise RxsError('RX_STATUS_IDENTITY_CHANGED')
            if status.operation not in [STOP,SNAPSHOT]:raise RxsError('STATUS_OPERATION_REQUIRED')
            if status.issued_sequence<self.binding.first_sequence-1:raise RxsError('STATUS_DATA_SEQUENCE_CONFLICT')
            if status.operation==STOP:
                status.require_quiescent()
                if status.issued_sequence<self.assembler.base-1 or any(row['sequence']>status.issued_sequence for row in self.assembler.snapshot()):
                    raise RxsError('STATUS_DATA_SEQUENCE_CONFLICT')
                if self.stop_status and status.issued_sequence!=self.stop_status.issued_sequence:raise RxsError('STOP_RANGE_CHANGED')
                self.stop_status=status
            self.last_status_cookie=status.cookie
            return status
        except RxsError as error:self.fail(error)

    def finish(self,*,now_us=None):
        self.stop()
        if self.finalized:return True
        if self.first_error or len(self.pending)>4:return False
        self.reserve_event_budget();now=self.clock() if now_us is None else now_us
        try:self.append_events(self.assembler.close(now))
        except RxmError as error:self.fail(error)
        self.finalized=True
        if self.stop_status and self.assembler.base<=self.stop_status.issued_sequence:
            self.unobserved_tail=(self.assembler.base,self.stop_status.issued_sequence)
        return True

    def snapshot(self):
        return dict(first_error=self.first_error,stopped=self.stopped,finalized=self.finalized,
            binding=self.binding,wire_datagrams=self.wire_datagrams,wire_bytes=self.wire_bytes,
            accepted_counts=dict(self.assembler.counts),retained_payload_bytes=self.assembler.retained_bytes,
            partial=self.assembler.snapshot(),pending=self.peek(),peak_pending=self.peak_pending,
            peak_pending_raw_bytes=self.peak_pending_raw_bytes,acknowledged_events=self.acknowledged_events,
            peak_pending_payload_bytes=self.peak_pending_payload_bytes,
            last_status_cookie=self.last_status_cookie,unobserved_tail=self.unobserved_tail,
            queue_overflow_reporting=self.prepared.metadata.get('overflow_reporting_enabled'),
            socket_metadata=dict(self.prepared.metadata),qualification=self.binding.qualification())
