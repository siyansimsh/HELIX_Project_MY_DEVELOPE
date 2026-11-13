"""Prefix accounting across explicit lifetime abort; no partial-frame CRC claim."""
import zlib
from .legacy_return_fault_analysis import axis,prefix
from .full_path import sum16
from ..storage import load,checked,descriptor,atomic_json,atomic_bytes


def fault_wire(path):
    frames=[];aborted=[];part=None;start=None;invalid=False;first_fault=None;violations=[]
    for line in path.read_text().splitlines():
        cycle,fatal,data,ctrl=line.split();cycle=int(cycle);fatal=int(fatal);control=int(ctrl,16)
        if fatal and first_fault is None:first_fault=cycle
        raw=int(data,16).to_bytes(8,'little')
        for lane,octet in enumerate(raw):
            if control>>lane&1:
                if octet==0xfb:
                    assert part is None and lane in [0,4]
                    assert first_fault is None or cycle==first_fault
                    part=bytearray();start=(cycle,lane);invalid=bool(fatal)
                elif octet==0xfd and part is not None:
                    assert part[:7]==b'\x55'*6+b'\xd5'and len(part)>=71
                    frames.append(dict(data=bytes(part[7:]),start=start,term=(cycle,lane),invalidated=invalid or bool(fatal)))
                    part=None;start=None
                elif octet==7 and part is None:pass
                else:
                    assert first_fault is not None,('healthy XGMII error',cycle,lane,octet)
                    if part is not None:
                        assert part[:7]==b'\x55'*6+b'\xd5'
                        aborted.append(dict(start=start,end=(cycle,lane),data=bytes(part[7:]),reason='LIFETIME_ABORT_CONTROL'))
                        part=None;start=None
                    if octet!=7:violations.append(dict(cycle=cycle,lane=lane,control=octet,scope='AFTER_LIFETIME_ABORT'))
            elif part is not None:
                part.append(octet);invalid=invalid or bool(fatal)
            else:
                assert first_fault is not None,('healthy orphan XGMII data',cycle,lane)
                violations.append(dict(cycle=cycle,lane=lane,data=octet,scope='AFTER_LIFETIME_ABORT'))
    if part is not None:
        assert first_fault is not None
        aborted.append(dict(start=start,end=None,data=bytes(part[7:]),reason='LIFETIME_ABORT_UNTERMINATED'))
    return frames,aborted,violations,first_fault


def analyze(root):
    work=root/'work';binding=load(root/'LEGACY_LIFETIME_INPUTS.json');native=load(root/'LEGACY_LIFETIME_NATIVE_QA.json')
    rows=[];total_wire=0
    assert len(binding['cases'])==len(native['cases'])==5
    for inp,c in zip(binding['cases'],native['cases']):
        case=inp['case'];warm=case>=2;assert case==c['case']
        counts=load(work/f'COUNTS_{case}.json');ret=load(work/f'RETURN_COUNTS_{case}.json')
        life=load(work/f'LIFETIME_COUNTS_{case}.json');tx=load(work/f'RETURN_TX_COUNTS_{case}.json');mb=load(work/f'MB_{case}_COUNTS.json')
        assert mb['original_writes']==(2 if case==0 else 0 if case==1 else 1)
        assert mb['front_faults']==mb['engine_faults']==0 and len(c['mailbox_requests'])==[176,26,101,101,101][case]
        sources=[checked(x['body']).read_bytes()for x in inp['frames']]
        raw,raw_partial=axis(work/f'RAW_{case}.hex');prefix(raw,raw_partial,sources)
        legacy,legacy_partial=axis(work/f'LEGACY_{case}.hex');prefix(legacy,legacy_partial,[b for b,x in zip(sources,inp['frames'])if x['kind']!='CONTROL'])
        ps,ps_partial=axis(work/f'PS_{case}.hex');prefix(ps,ps_partial,[bytes.fromhex(s)for s in inp['ps_payloads']])
        assert len(ps)==c['ps_consumers']
        hre,hre_partial=axis(work/f'HRE_{case}.hex');assert not hre_partial and hre==[checked(e['payload']).read_bytes()for e in c['events']if e['kind']==2]
        upload=checked(inp['rf_payload']).read_bytes();rf_in,rf_partial=axis(work/f'RF_IN_{case}.hex');rf_bytes=b''.join(rf_in)+rf_partial
        assert upload.startswith(rf_bytes)and len(rf_bytes)==8*counts['rf_inputs']
        rf_out=[tuple(int(x,16)for x in line.split())for line in(work/f'RF_OUT_{case}.hex').read_text().splitlines()]
        expected=[(int.from_bytes(upload[n:n+8],'little'),int(n//8>=1536 or n//8%16==15))for n in range(0,len(upload),8)]
        assert rf_out==expected[:len(rf_out)]and len(rf_out)==counts['rf_outputs']<=counts['rf_inputs']
        rin=[tuple(int(x,16)for x in line.split())for line in(work/f'RETURN_IN_{case}.hex').read_text().splitlines()]
        rout=[tuple(int(x,16)for x in line.split())for line in(work/f'RETURN_OUT_{case}.hex').read_text().splitlines()]
        assert rin==[(0xa17e000000000000+n,int(n%7==6))for n in range(len(rin))]
        assert rout==[(0xa17e000000000000+n,int(n>=96 or n%8==7),1)for n in range(len(rout))]
        assert len(rout)<=len(rin)<=113 and ret['input_words']==len(rin)and ret['output_words']==len(rout)
        selected=[];part=bytearray();owner=None
        for line in(work/f'RETURN_MAC_{case}.hex').read_text().splitlines():
            cycle,o,data,keep,last,user=line.split();o=int(o);keep=int(keep,16)
            if owner is None:owner=o
            assert o==owner and int(user,16)==0
            word=int(data,16).to_bytes(8,'little');part.extend(word[n]for n in range(8)if keep>>n&1)
            if int(last,16):selected.append((o,bytes(part),int(cycle)));part.clear();owner=None
        wire,aborted,violations,first_fault=fault_wire(work/f'LIFETIME_WIRE_{case}.hex')
        assert len(wire)<=len(selected)
        payloads=dict(PS=[],RF=[],HRT=[]);frames=[];arp=0
        for index,(frame,(o,body,last_cycle))in enumerate(zip(wire,selected)):
            data=frame['data'];padded=body.ljust(60,b'\0')
            assert data==padded+zlib.crc32(padded).to_bytes(4,'little')and last_cycle<frame['term'][0]
            if data[12:14]==b'\x08\x06':kind='ARP';arp+=1
            else:
                assert data[:14]==bytes.fromhex('0200000000020200000000010800')
                ip=data[14:];n=int.from_bytes(ip[2:4],'big');udp=ip[20:n]
                assert ip[0]==0x45 and ip[9]==17 and ip[12:20]==bytes.fromhex('c6336402c0000201')and sum16(ip[:20])==65535
                assert len(udp)==int.from_bytes(udp[4:6],'big')and sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp)==65535
                ports=(int.from_bytes(udp[:2],'big'),int.from_bytes(udp[2:4],'big'))
                if ports==(10001,10001):kind='RF'
                else:assert ports==(10000,42000)and len(udp)in [12,72];kind='PS'if len(udp)==12 else'HRT'
                payloads[kind].append(udp[8:])
            assert o==int(kind!='HRT')
            target=root/f'lifetime_frames/CASE_{case}_{index}.bin';atomic_bytes(target,data)
            frames.append(dict(kind=kind,wire=descriptor(target),start=frame['start'],term=frame['term'],
                invalidated_by_lifetime=frame['invalidated'],mac_last_cycle=last_cycle))
        for aborted_frame in aborted:
            assert warm and len(wire)<len(selected)
            body=selected[len(wire)][1].ljust(60,b'\0');expected_wire=body+zlib.crc32(body).to_bytes(4,'little')
            assert expected_wire.startswith(aborted_frame['data'])
            aborted_frame['prefix_hex']=aborted_frame.pop('data').hex()
        expected_ps=[e['ascii']['value'].to_bytes(4,'little')for e in c['events']if e['kind']==1]
        expected_hrt=[checked(e['pending_hrt']).read_bytes()[32:]for e in c['events']if e['kind']==2]
        expected_rf=[];rf_part=bytearray()
        for word,last,user in rout:
            rf_part.extend(word.to_bytes(8,'little'))
            if last:expected_rf.append(bytes(rf_part));rf_part.clear()
        for key,values in [('PS',expected_ps),('HRT',expected_hrt),('RF',expected_rf)]:assert payloads[key]==values[:len(payloads[key])]
        assert arp==1
        if not warm:
            assert first_fault is None and not aborted and not violations and not part
            assert life['flags']==life['fatal']==0 and life['valid']==1
            assert len(wire)==len(selected)==(35 if case==0 else 33)
            assert counts['rf_inputs']==counts['rf_outputs']==1553 and len(rin)==len(rout)==113
            assert counts['hidden_captures']==ret['hidden_captures']==0
            assert len(raw)==len(sources)and not raw_partial and len(legacy)==20 and not legacy_partial
            assert payloads==dict(PS=expected_ps,HRT=expected_hrt,RF=expected_rf)
        else:
            assert first_fault==life['fault_cycle']and life['flags']==[0,0,2,4,1][case]and life['fatal']==1 and life['valid']==0
            assert life['hrt_completed']==tx['hrt']==0 and life['core_owner_faults']&1
            assert c['final']==dict(faulted=1,pending=0,sequence=1)
            assert not any(e['kind']==4 for e in c['events'])
            event=next(e for e in c['events']if e['kind']==5);assert event['cycle']==first_fault
            if case==4:
                hrt=[f for f in frames if f['kind']=='HRT'];assert len(hrt)==1 and hrt[0]['term'][0]==first_fault and hrt[0]['invalidated_by_lifetime']
        total_wire+=len(wire)
        rows.append(dict(case=case,counts=counts,return_counts=ret,lifetime=life,tx_counts=tx,mailbox=mb,frames=frames,
            aborted_wire_frames=aborted,post_fault_control_or_orphan_observations=violations,
            complete_mac_frames_not_observed_on_wire=len(selected)-len(wire),partial_mac_bytes=len(part),
            raw_partial_bytes=len(raw_partial),legacy_partial_bytes=len(legacy_partial),ps_partial_bytes=len(ps_partial),
            accepted_upload_words=counts['rf_inputs'],output_upload_words=len(rf_out),unaccepted_upload_words=1553-counts['rf_inputs'],
            accepted_return_words=len(rin),output_return_words=len(rout),invalidated_or_unobserved_accepted_return_words=len(rin)-len(rout),unaccepted_return_words=113-len(rin),
            volatile_core_counters_reset_on_fence=warm,
            traces={p.name:descriptor(p)for p in work.glob(f'*_{case}.hex')}))
    units=[load(work/f'LIFETIME_UNIT_{i}.json')for i in range(7)]
    assert [r['first_flags']for r in units]==[1,2,4,1,2,4,6]
    assert [r['final_flags']for r in units]==[1,3,5,1,3,5,7]
    assert all(r['cold_valid']==1 and r['final_valid']==0 for r in units)
    atomic_json(root/'LEGACY_LIFETIME_QA.json',dict(schema='HELIX_LEGACY_LIFETIME_QA_V1',status='PASS_DIGITAL_RESET_LIFETIME_FENCE_AND_C_OWNER',
        input=descriptor(root/'LEGACY_LIFETIME_INPUT.json'),native=descriptor(root/'LEGACY_LIFETIME_NATIVE_QA.json'),cases=rows,guard_units=units,
        completed_wire_frames=total_wire,new_mailbox_callbacks=505,new_original_vhdl_writes=5,
        source='FIVE_FRESH_MODEL_CASES_NOT_OLD_RUN_REPLAY',actual_firmware_or_irq_delivery=False,physical_dma_quiescence_or_rf_stop_qualified=False,
        partial_or_unaccepted_words_are_crc_failures=False,full_cdc_or_physical_clock_reset_timing_qualified=False,continuous_throughput_qualified=False,
        new_fft_runs=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
