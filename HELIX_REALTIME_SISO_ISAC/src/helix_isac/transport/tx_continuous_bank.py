"""Decode TCC1 frozen RF observations without treating them as live/BOOT proof."""
from dataclasses import dataclass


class BankError(ValueError):
    def __init__(self,reason,bank=None):
        super().__init__(reason);self.bank=bank


@dataclass(frozen=True)
class Bank:
    words: tuple[int,...]

    def __post_init__(self):
        if len(self.words)!=44 or any(type(w)is not int or not 0<=w<2**32 for w in self.words):
            raise BankError('TCC1 requires44 unsigned32-bit words')
        if self.words[:3]!=(0x31434354,0x10000,44) or self.words[3]&~0x7ff:
            raise BankError('TCC1 header/version/reserved flags')
        if self.cookie==0 or self.operation not in [1,2,3,4]:raise BankError('TCC1 invalid response identity')

    def u64(self,index):return self.words[index]|(self.words[index+1]<<32)
    @property
    def flags(self):return self.words[3]
    @property
    def nonce(self):return self.u64(4)
    @property
    def epoch(self):return self.u64(6)
    @property
    def cookie(self):return self.u64(8)
    @property
    def operation(self):return self.words[37]
    @property
    def fault(self):return self.words[22]
    @property
    def bridge_fault(self):return self.words[36]
    @property
    def healthy(self):return not(self.flags&128 or self.fault or self.bridge_fault)
    @property
    def stages(self):return tuple(self.u64(i)for i in [10,12,14,16,18,20])
    @property
    def stage_order_valid(self):
        b,c,r,p,s,d=self.stages
        return b>=c>=r>=p>=d and r>=s>=d and b-d<=2 and s-d<=1

    def verify(self,*,cookie,nonce,epoch,operation,transport_fault,profile=None,context_epoch=None):
        """Validate a held request; epoch0 is an explicit read-only bootstrap."""
        if transport_fault:raise BankError('TCC1 transport lifetime poisoned',self)
        if (self.cookie,self.u64(38),self.u64(42),self.operation)!=(cookie,nonce,epoch,operation):
            raise BankError('TCC1 request/response identity mismatch',self)
        if epoch!=0 and self.epoch!=epoch:raise BankError('TCC1 stale RF epoch',self)
        if context_epoch is not None and self.epoch!=context_epoch:
            raise BankError('TCC1 observation belongs to an older known context',self)
        if epoch==0 and operation!=4:raise BankError('TCC1 bootstrap only accepts snapshot',self)
        if profile is not None and self.u64(40)!=profile:raise BankError('TCC1 RF profile changed',self)
        if operation==4:
            if epoch and self.nonce not in [0,nonce]:raise BankError('TCC1 stale RF instance nonce',self)
            return 'SNAPSHOT'if self.healthy and self.stage_order_valid else 'FAULT_SNAPSHOT'
        if self.nonce!=nonce or not self.flags&256:raise BankError('TCC1 command effect unconfirmed',self)
        if operation==3:
            if self.flags&32 or self.bridge_fault:
                raise BankError('TCC1 cancel ingress effect unconfirmed',self)
            return 'CANCEL_ACK_WITH_CORE_FAULT'if self.fault&~256 else 'CANCEL_ACK_INGRESS_FENCED'
        if profile is None or not self.flags&1024:
            raise BankError('TCC1 command lacks a verified profile identity',self)
        if not self.healthy or not self.stage_order_valid:raise BankError('TCC1 faulted command response',self)
        if operation==1 and self.flags&3!=3:raise BankError('TCC1 ARM not active in RF domain',self)
        if operation==2 and not self.flags&512:raise BankError('TCC1 END not issued in RF domain',self)
        return 'ARM_APPLIED'if operation==1 else 'END_APPLIED'
