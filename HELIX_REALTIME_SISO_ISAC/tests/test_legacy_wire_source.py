"""Actual C LWE consumer; saved RTL banks and explicit synthetic CSR callbacks."""
from pathlib import Path
import ctypes as C,os,unittest
from helix_isac.storage import PROJECT,load,checked
from wire_event_checks import NOW,READ,WRITE


class LegacyWireSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if value:=os.environ.get('HELIX_LEGACY_WIRE_TEST_ROOT'):cls.root=Path(value)
        else:cls.root=Path(checked(load(PROJECT/'results/legacy_completion_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent
        b=load(cls.root/'NATIVE_INPUT.json');cls.lib=lib=C.CDLL(str(checked(b['binary'])))
        cls.banks=[[int(v,16) for v in checked(pin).read_text().split()] for pin in b['rtl_banks']]
        lib.hle_size.restype=C.c_size_t
        lib.hle_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,NOW,READ,WRITE,C.c_void_p]
        lib.hle_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.hle_begin.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t,C.c_uint64]
        lib.hle_poll.argtypes=[C.c_void_p,C.c_uint64,*([C.POINTER(C.c_uint64)]*3)]
        lib.hle_ack.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64];lib.hle_poison.argtypes=[C.c_void_p]
        lib.hle_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64),C.POINTER(C.c_uint32)]

    def fixture(self):
        lib=self.lib;s=C.create_string_buffer(lib.hle_size());reg={0:0x3145574c,4:0x10000,8:0,12:0,16:0,20:0,24:0,28:0,36:512,40:0,44:0,56:0,60:0,124:0,128:0}
        stage={};ctx=dict(clock=0,history=[],ready=False,generation=0,fail_at=None,mutate=None,fail_ack=False,reenter=False,poison=False,errors=[])
        def access(kind,offset,value=0):
            ctx['clock']+=1;ctx['history'].append((kind,offset,value))
            if ctx['fail_at']==len(ctx['history']):return -1,None
            if ctx['poison']:lib.hle_poison(s);return -1,None
            if ctx['reenter']:
                ctx['reenter']=False;lib.hle_bind(s,1000000);return 0,0
            if kind=='W':
                if offset!=32:stage[offset]=value
                elif value==1:reg.update({40:stage[64],44:stage[68],8:33})
                elif value==2:
                    reg.update({96:stage[72],100:stage[76],104:stage[80],108:stage[84],112:stage[88],8:3});ctx['ready']=False
                elif value==3:
                    ctx['generation']+=1;bank=self.banks[reg[24]][:]
                    bank[24]=ctx['generation'];bank[25]=0
                    if not ctx['ready']:
                        bank[2]=19;bank[11]=0
                        for n in [12,14,16,18]:bank[n]=reg[24]
                        bank[20]=reg[56];bank[21]=reg[60]
                    if ctx['mutate']:ctx['mutate'](bank)
                    for i,v in enumerate(bank):reg[256+4*i]=v
                    reg[8]=21 if ctx['ready'] else 19
                elif value==4:reg[8]=5 if ctx['ready'] else 3
                elif value==5:
                    reg.update({24:reg[24]+1,56:reg[96],60:reg[100],124:reg[104],128:reg[108],8:33})
                    if ctx['fail_ack']:ctx['fail_at']=len(ctx['history'])+1
                return 0,0
            if offset==8 and reg[8] in [3,5]:return 0,5 if ctx['ready'] else 3
            return 0,reg.get(offset,0)
        def read(_,offset,deadline,data):
            try:
                code,value=access('R',offset)
                if not code:data[0]=value
                return code
            except BaseException as error:ctx['errors'].append(repr(error));return -1
        def write(_,offset,value,deadline):
            try:return access('W',offset,value)[0]
            except BaseException as error:ctx['errors'].append(repr(error));return -1
        now=NOW(lambda _:ctx['clock']);rd=READ(read);wr=WRITE(write)
        self.addCleanup(lambda:(s,now,rd,wr,ctx))
        self.assertEqual(lib.hle_init(s,len(s),777,128,now,rd,wr,None),0);self.assertEqual(lib.hle_bind(s,1000000),0)
        return s,reg,stage,ctx

    def begin(self,x,ticket=6,tx=6):self.assertEqual(self.lib.hle_begin(x[0],ticket,tx,bytes.fromhex('0500feca'),4,1000000),0)
    def poll(self,x):
        values=[C.c_uint64(0xaaaa),C.c_uint64(0xbbbb),C.c_uint64(0xcccc)]
        code=self.lib.hle_poll(x[0],1000000,*[C.byref(v) for v in values]);return code,[v.value for v in values]
    def diag(self,x):
        f=C.c_uint32();p=C.c_uint32();d=C.c_uint32();r=C.c_uint64();b=(C.c_uint32*32)()
        self.assertEqual(self.lib.hle_diagnostics(x[0],C.byref(f),C.byref(p),C.byref(d),C.byref(r),b),0)
        return f.value,p.value,d.value,r.value
    def sticky(self,x):
        before=len(x[3]['history']);self.assertEqual(self.diag(x)[0],1)
        self.assertLess(self.lib.hle_bind(x[0],1000000),0);self.assertLess(self.lib.hle_begin(x[0],9,8,b'abcd',4,1000000),0)
        self.assertEqual(len(x[3]['history']),before)

    def test_two_saved_rtl_banks_same_value_distinct_rx_and_tx_sequences(self):
        x=self.fixture();self.begin(x);x[3]['ready']=True
        self.assertEqual(self.poll(x),(1,[777,6,6]));self.assertEqual(self.poll(x),(0,[0xaaaa,0xbbbb,0xcccc]))
        self.assertEqual(self.lib.hle_ack(x[0],6,6,1000000),0)
        self.begin(x,9,8);x[3]['ready']=True;self.assertEqual(self.poll(x),(1,[777,9,8]))
        self.assertEqual(self.lib.hle_ack(x[0],9,8,1000000),0);self.assertEqual(self.diag(x),(0,0,0,2));self.assertFalse(x[3]['errors'])

    def test_pending_bank_does_not_publish_or_complete_then_exact_event(self):
        x=self.fixture();self.begin(x);self.assertEqual(self.poll(x),(0,[0xaaaa,0xbbbb,0xcccc]));self.assertEqual(self.diag(x)[2],0)
        x[3]['ready']=True;self.assertEqual(self.poll(x),(1,[777,6,6]))

    def test_snapshot_field_corruption_never_releases_a_success(self):
        for index in [0,1,2,3,4,6,8,10,11,12,14,16,18,20,22,24,26,27,28,30]:
            with self.subTest(index=index):
                x=self.fixture();self.begin(x);x[3]['ready']=True
                def mutate(bank):bank[index]=0 if index==24 else bank[index]+(1000000 if index==26 else 1)
                x[3]['mutate']=mutate;code,values=self.poll(x)
                self.assertLess(code,0);self.assertEqual(values,[0xaaaa,0xbbbb,0xcccc]);self.sticky(x)

    def test_wrong_ack_or_ack_before_delivery_does_not_retire(self):
        for ticket,tx,ready in [(7,6,True),(6,7,True),(6,6,False)]:
            x=self.fixture();self.begin(x)
            if ready:x[3]['ready']=True;self.assertEqual(self.poll(x)[0],1)
            self.assertLess(self.lib.hle_ack(x[0],ticket,tx,1000000),0);self.assertEqual(self.diag(x)[3],0);self.sticky(x)

    def test_failed_ack_readback_retains_uncertain_pending_without_retry(self):
        x=self.fixture();self.begin(x);x[3]['ready']=True;self.assertEqual(self.poll(x)[0],1);x[3]['fail_ack']=True
        self.assertLess(self.lib.hle_ack(x[0],6,6,1000000),0)
        self.assertEqual(x[1][24],1);self.assertEqual(self.diag(x),(1,1,1,0));self.sticky(x)

    def test_deadline_backward_clock_and_callback_reentry_are_sticky(self):
        for variant in ['expired','backward','reenter','poison']:
            x=self.fixture();self.begin(x)
            if variant=='expired':code=self.lib.hle_poll(x[0],x[3]['clock'],*[C.byref(C.c_uint64()) for _ in range(3)])
            elif variant=='backward':x[3]['clock']=0;code=self.poll(x)[0]
            else:x[3][variant]=True;code=self.poll(x)[0]
            self.assertLess(code,0);self.sticky(x)

    def test_callback_failures_never_publish_outputs_or_ack(self):
        for n in [1,2,3,4,5,6,12,24,38,40]:
            x=self.fixture();self.begin(x);x[3]['ready']=True;x[3]['fail_at']=len(x[3]['history'])+n
            code,values=self.poll(x);self.assertLess(code,0);self.assertEqual(values,[0xaaaa,0xbbbb,0xcccc]);self.sticky(x)

    def test_bad_length_replayed_ticket_or_replayed_tx_rejected_before_io(self):
        for ticket,tx,length in [(0,6,4),(6,0,4),(6,6,3),(6,6,5),(2**64-1,6,4),(6,2**64-1,4)]:
            x=self.fixture();before=len(x[3]['history']);self.assertLess(self.lib.hle_begin(x[0],ticket,tx,b'12345',length,1000000),0)
            self.assertEqual(len(x[3]['history']),before);self.sticky(x)
        for ticket,tx in [(6,8),(9,6)]:
            x=self.fixture();self.begin(x);x[3]['ready']=True;self.poll(x);self.assertEqual(self.lib.hle_ack(x[0],6,6,1000000),0)
            before=len(x[3]['history']);self.assertLess(self.lib.hle_begin(x[0],ticket,tx,b'1234',4,1000000),0);self.assertEqual(len(x[3]['history']),before)
