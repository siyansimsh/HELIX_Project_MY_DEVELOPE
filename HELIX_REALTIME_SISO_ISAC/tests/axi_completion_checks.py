"""Consume actual frozen RTL banks through native decoder/HRC, with no bus I/O."""
import ctypes as C
from pathlib import Path
import re,struct,sys
from helix_isac.storage import descriptor,atomic_json,load
import register_rpc_checks as rpc


def main(library,root):
    lib=C.CDLL(str(library));rpc.LIB=lib
    lib.hrc_service_size.restype=C.c_size_t
    lib.hrc_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,rpc.NOW,rpc.IO,C.c_void_p]
    lib.hrc_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
    lib.hrc_offset_allowed.argtypes=[C.c_uint32,C.c_uint32,C.c_uint32]
    lib.axp_decode.argtypes=[C.POINTER(C.c_uint32),C.c_uint64,C.c_uint64,*([C.c_uint32]*7),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    rows=[];mutants=[];representative=None
    def consume(words,meta):
        array=(C.c_uint32*24)(*words);data=C.c_uint32(0xdeadbeef);response=C.c_uint32(0xfeedface)
        nonce,tag,op,window,offset,value,strobe,budget,faults=meta[:9]
        code=lib.axp_decode(array,nonce,tag,op,window,offset,value,strobe,budget,faults,C.byref(data),C.byref(response))
        if code:assert (data.value,response.value)==(0xdeadbeef,0xfeedface)
        return code,data.value,response.value
    for path in sorted((root/'work').glob('AXT_*.hex')):
        words=[int(line,16) for line in path.read_text().splitlines()]
        meta_path=path.with_suffix('.meta');meta=[int(value,16) for value in meta_path.read_text().split()]
        assert len(words)==24 and len(meta)==14
        unit=re.match(r'AXT_U(\d+)_(\d+)',path.stem)
        expected_outcome=0
        if unit:
            case,index=map(int,unit.groups())
            if 4<=case<=9:expected_outcome=1
            elif case in [11,20]:expected_outcome=4
            elif case==12:expected_outcome=3
            elif case in [15,16] or (case==14 and index==1):expected_outcome=2
        assert words[2]==expected_outcome,(path,words[2],expected_outcome)
        should_accept=words[2]==0 and meta[8] in [0,64] and words[15]!=1
        code,data,response=consume(words,meta)
        assert (code==0)==should_accept,(path,code,words,meta)
        if should_accept:
            assert (data,response)==(words[16],words[15])
            if representative is None:representative=(words,meta)
        def backend(*args):
            actual=consume(words,meta)
            if actual[0]:raise ValueError('frozen AXI result not admissible')
            return actual[1:]
        service=rpc.Service(backend)
        request=rpc.request(op=meta[2],window=meta[3],offset=meta[4],value=meta[5],strobe=meta[6])
        reply=rpc.WIRE.unpack(service.handle(request))
        if not lib.hrc_offset_allowed(meta[2],meta[3],meta[4]):
            assert reply[10:12]==(5,0) and not service.calls
        elif should_accept:
            assert reply[9:12]==(response,0,3) and len(service.calls)==1
        else:
            assert reply[10:12]==(6,1) and len(service.calls)==1
        rows.append(dict(bank=descriptor(path),request_and_live=descriptor(meta_path),outcome=words[2],flags=words[3],
            handshake_mask=words[17],live_mask=meta[9],live_faults=meta[8],late_valid=bool(meta[11]),late_response=meta[12],late_data=meta[13],
            native_decode_status=code,accepted_response=response if not code else None,
            hrc_transaction=1,engine_tag=meta[1],hrc_reply_hex=rpc.WIRE.pack(*reply).hex(),
            source_kind='SAVED_RTL_COMPLETION_CONSUMPTION_NOT_LIVE_RPC'))
    assert len(rows)==32,len(rows)
    original,meta=representative
    for index in [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,17,18]:
        words=original[:]
        if index==14:words[index]=0
        else:words[index]^=1
        assert consume(words,meta)[0]!=0,(index,words)
        mutants.append(index)
    changed=meta[:];changed[8]|=1
    assert consume(original,changed)[0]!=0
    counts=load(root/'work/AXT_REAL_COUNTS.json')
    assert counts==dict(engine_banks=10,original_vhdl_writes=2,original_vhdl_reads=4,profile_ready=1,config_faults=0,engine_faults=64)
    for index in range(21):
        unit=load(root/'work'/f'AXT_UNIT_{index}.json')
        if index in [15,16,17]:assert unit['aw']==unit['w']==unit['ar']==unit['b']==unit['r']==0
    labels=re.findall(r'^PASS (\w+)$',(root/'simulate/stdout').read_text(),re.M)
    assert len(labels)==22 and len(set(labels))==22
    result=dict(schema='HELIX_AXI_TRANSACTION_QA_V1',status='PASS_FROZEN_AXI_BANKS_NATIVE_DECODER_AND_HRC_REPLAY',
        rtl_scenarios=labels,actual_frozen_banks=len(rows),actual_target_banks=10,
        original_vhdl_writes=2,original_vhdl_reads=4,banks=rows,native_bank_mutations_rejected=mutants,
        reset_after_completion_rejected=True,axi_response_is_observed_handshake=True,
        actual_target_clock_period_ns=10,actual_converter_included=False,
        ps_mmio_frontend_integrated=False,new_device_mmio_calls=0,live_fresh_rpc_proven=False,
        hardware_accessed=False,rf_operations=0,new_cb_tb_crc_evaluations=0,new_fft_or_mac_simulations=0)
    atomic_json(root/'AXI_TRANSACTION_QA.json',result)
    print(result['status'],len(rows),'frozen banks/22 RTL scenarios')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
