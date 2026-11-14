"""Live file-bridge bulk tail; actual HSU C, RTL mode/parser/MAC, fake IOC/loader."""
import ctypes as C,os
from pathlib import Path
from helix_isac.processes import process_identity
from helix_isac.storage import load,checked,descriptor,atomic_bytes,atomic_json
from helix_isac.transport.shared_control_rx import udp_body
from helix_isac.transport.control_rx_ingress import xgmii
from helix_isac.transport.ps_bulk_validation import synthetic
from test_ssb_upload import Ops,NOW,MODE,BEGIN,POLL,ABORT,Diagnostic
from test_ps_rx_dispatch import Reply
from test_dma_rx_owner import View

def run_bulk_tail(root,bridge,guard):
    binding=load(root/'BULK_FULL_INPUT.json');lib=C.CDLL(str(checked(binding['ssb_binary'])))
    library=checked(binding['ssb_binary']);inode=library.stat().st_ino
    matches=[v for v in Path('/proc/self/maps').read_text().splitlines() if v.split()[-1]==str(library) and int(v.split()[4])==inode]
    assert matches
    atomic_json(root/'BULK_HSU_RUNTIME_LIBRARY.json',dict(status='RETAINED_HSU_LIBRARY_MAPPED_IN_FRESH_ACTOR',
        pid=os.getpid(),process_identity=process_identity(os.getpid()),binary=binding['ssb_binary'],inode=inode,matching_mappings=matches))
    lib.hsu_size.restype=C.c_size_t
    lib.hsu_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,C.c_uint32,C.POINTER(Ops)]
    lib.hsu_prepare.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64]
    lib.hsu_ack_complete.argtypes=[C.c_void_p,C.POINTER(Reply),C.c_uint64,C.c_int]
    lib.hsu_ingest.argtypes=[C.c_void_p,C.POINTER(View)]
    lib.hsu_step.argtypes=[C.c_void_p];lib.hsu_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic)]
    first=len(bridge.rows);serial=0;packet=9;sessions=[];wire_inputs=[]
    def access(kind,offset=0,value=0):
        result,response=bridge.access(kind,offset,value);assert response==0
        if kind!=65:assert guard.poll()==0
        return result
    def rd(offset):return access(60,offset)
    def wr(offset,value):access(61,offset,value)
    def send(payload):
        nonlocal serial
        serial+=1;body=udp_body(payload,10000).ljust(60,b'\0')
        import zlib
        raw=body+zlib.crc32(body).to_bytes(4,'little');words=xgmii(raw)
        pin=root/f'fresh/BULK_WIRE_{serial}.bin';atomic_bytes(pin,raw)
        atomic_bytes(bridge.work/f'BULK_WIRE_{serial}.hex',''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
        wire_inputs.append(descriptor(pin));access(62,serial,len(words))
    def receive():
        nonlocal packet
        packet+=1;access(64,packet)
        pin=descriptor(bridge.work/f'PS_DMA_RX_{packet}.hex');buf=bytearray()
        rows=checked(pin).read_text().splitlines();assert rows
        for i,line in enumerate(rows):
            d,k,last=[int(v,16) for v in line.split()];assert 0<k<=255 and k&(k+1)==0 and last==int(i==len(rows)-1)
            buf.extend(d.to_bytes(8,'little')[:k.bit_count()])
        return bytes(buf),pin
    assert rd(0)==0x314d4250 and rd(4)==0x10000 and rd(0x30)==8192 and rd(0x34)==32768
    for upload,data in [(9,checked(binding['canonical_binary']).read_bytes()),(10,synthetic(16400)),(11,synthetic(57344))]:
        start_wire=len(wire_inputs);pins=[];pieces=[];errors=[];events=[]
        command=f'loadSSB {len(data)} \n'.encode();send(command);actual,pin=receive();pins.append(pin);assert actual==command
        request_ticket=packet
        source=C.create_string_buffer(data);cap=(len(data)+63)//64*64;backing=C.create_string_buffer(cap+63);buffer=(C.addressof(backing)+63)&~63
        state=C.create_string_buffer(lib.hsu_size());context=dict(loaded=None,ready=False)
        def enter(_,life,tag,total,deadline):
            try:
                assert (life,tag,total)==(777,upload,len(data)) and rd(8)&4 and not rd(0xc) and not rd(0x3c)
                for off,value in [(0x40,life&0xffffffff),(0x44,life>>32),(0x48,tag),(0x4c,0),(0x50,total)]:wr(off,value)
                assert rd(0x2c)==31;wr(0x38,1)
                assert rd(8)&3==3 and rd(0x10)==life and rd(0x18)==tag and rd(0x20)==total and rd(0x24)==rd(0x28)==total
                events.append('actual_rtl_enter');return 0
            except BaseException as e:errors.append(repr(e));return -1
        def begin(_,pointer,length,deadline):context['loaded']=C.string_at(pointer,length);events.append('constructed_loader_begin');return 0
        def poll(_,deadline):return int(context['ready'])
        def leave(_,deadline):
            try:
                assert rd(8)&8 and rd(0x24)==rd(0x28)==0;wr(0x38,2)
                assert rd(8)&3==1 and not rd(0xc) and not rd(0x3c)
                events.append('actual_rtl_leave');return 0
            except BaseException as e:errors.append(repr(e));return -1
        callbacks=NOW(lambda _:bridge.cycle*64//10000),MODE(enter),BEGIN(begin),POLL(poll),POLL(leave),ABORT(lambda _:events.append('abort'))
        ops=Ops(None,*callbacks)
        assert lib.hsu_init(state,len(state),source,len(data),buffer,cap,777,upload,1000000,C.byref(ops))==0
        cmd=C.create_string_buffer(actual);assert lib.hsu_prepare(state,cmd,len(actual),request_ticket,11+upload)==0,errors
        ack=C.create_string_buffer(b'\x10\0\0\0');reply=Reply(C.addressof(ack),4,777,request_ticket,0,1)
        assert lib.hsu_ack_complete(state,C.byref(reply),11+upload,1)==0
        held=upload in [9,10]
        if held:access(63,0,1)
        for offset in range(0,len(data),8192):
            part=data[offset:offset+8192];send(part)
            if not held:
                received,pin=receive();assert received==part;pins.append(pin);pieces.append(received)
                buf=C.create_string_buffer(received);view=View(C.addressof(buf),len(received),777,packet)
                assert lib.hsu_ingest(state,C.byref(view))==0
        access(66,0)
        next_command=b'readReg 0x00000006\n';send(next_command);access(66,1)
        assert rd(8)&16 and rd(8)&2
        if held:
            access(63,0,0)
            for offset in range(0,len(data),8192):
                received,pin=receive();assert received==data[offset:offset+8192];pins.append(pin);pieces.append(received)
                buf=C.create_string_buffer(received);view=View(C.addressof(buf),len(received),777,packet)
                assert lib.hsu_ingest(state,C.byref(view))==0
        access(66,2);assert lib.hsu_step(state)==0 and context['loaded']==data
        assert lib.hsu_step(state)==0 and rd(8)&2 and rd(8)&16
        context['ready']=True;assert lib.hsu_step(state)==1,errors
        received,pin=receive();assert received==next_command;pins.append(pin)
        d=Diagnostic();assert lib.hsu_diagnostics(state,C.byref(d))==0 and d.phase==5 and not errors
        expected=root/f'fresh/BULK_{upload}_EXPECTED.bin';out=root/f'fresh/BULK_{upload}_RECEIVED.bin'
        atomic_bytes(expected,data);atomic_bytes(out,C.string_at(buffer,len(data)));assert b''.join(pieces)==data
        sessions.append(dict(upload=upload,bytes=len(data),datagrams=[len(v) for v in pieces],expected=descriptor(expected),received=descriptor(out),
            phase=d.phase,mode_entered=bool(d.mode_entered),mode_left=bool(d.mode_left),loader_pending_kept_bulk=True,
            next_command_held_before_leave=True,next_command_after_leave=received.hex(),dma_held_during_ingress=held,
            wire_inputs=wire_inputs[start_wire:],dma_packets=pins,events=events,errors=errors))
    # Ordinary ASCII128 must still drop, then ASCII127 must recover, after bulk.
    send(b'R'*128);send(b'readReg 0x00000006\n'+b' '*108);received,pin=receive();assert len(received)==127
    access(65,0,packet)
    atomic_json(root/'BULK_FULL_C_QA.json',dict(status='PASS_FRESH_FULL_TOP_RAW_BULK_HSU_AND_DEFERRED_ASCII',sessions=sessions,source_rows=bridge.rows[first:],
        ssb_binary=binding['ssb_binary'],runtime_library=descriptor(root/'BULK_HSU_RUNTIME_LIBRARY.json'),actual_ps_csr_bfm=True,concurrent_hsu_rtl_actor=True,
        mode_callbacks_read_fresh_rtl=True,ack_wire_retirement_and_loader_constructed=True,
        normal_hms_rx_owner_controls_bulk=False,dma_ioc_cache_and_reserved_ddr_are_models=True,
        ascii128_rejected_ascii127_recovered=pin,physical_or_25ms_qualified=False,hardware_accessed=False))
