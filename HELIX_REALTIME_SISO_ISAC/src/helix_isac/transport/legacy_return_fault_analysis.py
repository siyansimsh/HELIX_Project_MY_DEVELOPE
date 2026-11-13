"""Exact same-run prefixes and C lifecycle, including intentionally fenced TX."""
import zlib
from .platform_mac import decode_xgmii
from .full_path import sum16
from ..storage import load,checked,descriptor,atomic_bytes,atomic_json


def axis(path):
    frames=[];part=bytearray()
    for line in path.read_text().splitlines():
        fields=[int(x,16)for x in line.split()];data,keep,last=fields[:3]
        assert len(fields)in [3,4]and (len(fields)==3 or fields[3]==0)
        assert 0<keep<=255 and (last or keep==255)and keep&(keep+1)==0
        raw=data.to_bytes(8,'little');part.extend(raw[j]for j in range(8)if keep>>j&1)
        if last:frames.append(bytes(part));part.clear()
    return frames,bytes(part)


def prefix(observed,partial,expected):
    assert len(observed)<=len(expected)and observed==expected[:len(observed)]
    if partial:assert len(observed)<len(expected)and expected[len(observed)].startswith(partial)


def analyze(root,*,output=None):
    if output is None:output=root
    else:
        output=output.resolve();output.mkdir(parents=True,exist_ok=False)
        assert output!=root.resolve()
    work=root/'work';binding=load(root/'LEGACY_RETURN_FAULT_INPUTS.json')
    native=load(root/'LEGACY_RETURN_FAULT_NATIVE_QA.json');rows=[];wire_count=0
    assert len(native['cases'])==len(binding['cases'])==5
    for inp,c in zip(binding['cases'],native['cases']):
        case=inp['case'];assert case==c['case'];fault_case=case in [1,2]
        counts=load(work/f'COUNTS_{case}.json');ret=load(work/f'RETURN_COUNTS_{case}.json')
        tx=load(work/f'RETURN_TX_COUNTS_{case}.json');f=load(work/f'RETURN_FAULT_COUNTS_{case}.json')
        mb=load(work/f'MB_{case}_COUNTS.json')
        assert mb['original_writes']==int(case!=0)and mb['original_reads']==0
        assert mb['front_faults']==mb['engine_faults']==0
        assert len(c['mailbox_requests'])==(26 if case==0 else 101)
        assert counts['hidden_captures']==ret['hidden_captures']==0
        sources=[checked(x['body']).read_bytes()for x in inp['frames']]
        raw,raw_partial=axis(work/f'RAW_{case}.hex');prefix(raw,raw_partial,sources)
        legacy,legacy_partial=axis(work/f'LEGACY_{case}.hex')
        prefix(legacy,legacy_partial,[b for b,x in zip(sources,inp['frames'])if x['kind']!='CONTROL'])
        ps,ps_partial=axis(work/f'PS_{case}.hex')
        expected_ps=[bytes.fromhex(s)for s in inp['ps_payloads']]
        assert ps==expected_ps and len(ps)==3 and not ps_partial
        hre,hre_partial=axis(work/f'HRE_{case}.hex')
        assert not hre_partial and hre==[checked(e['payload']).read_bytes()for e in c['events']if e['kind']==2]
        expected_upload=checked(inp['rf_payload']).read_bytes()
        rf_in,rf_partial=axis(work/f'RF_IN_{case}.hex');rf_in_bytes=b''.join(rf_in)+rf_partial
        assert expected_upload.startswith(rf_in_bytes)
        prefix(rf_in,rf_partial,[body[42:42+int.from_bytes(body[38:40],'big')-8]
            for body,frame in zip(sources,inp['frames'])if frame['kind']=='RF'])
        assert len(rf_in_bytes)==8*counts['rf_inputs']
        rf_out=[tuple(int(s,16)for s in line.split())for line in(work/f'RF_OUT_{case}.hex').read_text().splitlines()]
        expected_out=[(int.from_bytes(expected_upload[n:n+8],'little'),int(n//8>=1536 or n//8%16==15))for n in range(0,len(expected_upload),8)]
        assert rf_out==expected_out[:len(rf_out)]and len(rf_out)==counts['rf_outputs']>0
        assert len(rf_out)<=counts['rf_inputs']<=1553
        rin=[tuple(int(s,16)for s in line.split())for line in(work/f'RETURN_IN_{case}.hex').read_text().splitlines()]
        rout=[tuple(int(s,16)for s in line.split())for line in(work/f'RETURN_OUT_{case}.hex').read_text().splitlines()]
        assert [x[0]for x in rin]==[0xa17e000000000000+n for n in range(len(rin))]
        assert rin==[(0xa17e000000000000+n,int(n%7==6))for n in range(len(rin))]
        assert rout==[(0xa17e000000000000+n,int(n>=96 or n%8==7),1)for n in range(len(rout))]
        assert len(rout)<=len(rin)<=113 and len(rout)==ret['output_words']and len(rin)==ret['input_words']
        if not fault_case:
            assert len(raw)==len(sources)and not raw_partial and len(legacy)==20 and not legacy_partial
            assert len(rf_out)==counts['rf_inputs']==1553 and rf_in_bytes==expected_upload
            assert len(rin)==len(rout)==113
        else:
            assert len(rf_out)<=1536 and len(rout)<=96
        # Complete accepted MAC frames must appear unchanged on actual XGMII.
        selected=[];part=bytearray();owner=None
        for line in(work/f'RETURN_MAC_{case}.hex').read_text().splitlines():
            cycle,o,data,keep,last,user=line.split();o=int(o);keep=int(keep,16)
            assert int(user,16)==0 and 0<keep<=255
            if owner is None:owner=o
            assert o==owner
            raw_word=int(data,16).to_bytes(8,'little');part.extend(raw_word[j]for j in range(8)if keep>>j&1)
            if int(last,16):selected.append((o,bytes(part),int(cycle)));part.clear();owner=None
        wire,starts,terms=decode_xgmii((work/f'TX_XGMII_{case}.hex').read_text().splitlines())
        assert len(wire)==len(selected)>0
        payloads=dict(PS=[],RF=[],HRT=[]);frames=[];arp=0
        for index,(data,(o,body,last_cycle))in enumerate(zip(wire,selected)):
            padded=body.ljust(60,b'\0');assert data==padded+zlib.crc32(padded).to_bytes(4,'little')
            assert last_cycle<terms[index][0]
            if data[12:14]==b'\x08\x06':kind='ARP';arp+=1
            else:
                assert data[:14]==bytes.fromhex('0200000000020200000000010800')
                ip=data[14:];length=int.from_bytes(ip[2:4],'big')
                assert ip[0]==0x45 and sum16(ip[:20])==65535 and ip[9]==17
                assert ip[12:20]==bytes.fromhex('c6336402c0000201')
                udp=ip[20:length];n=int.from_bytes(udp[4:6],'big');assert len(udp)==n and n>=8
                assert udp[6:8]!=b'\0\0'and sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp)==65535
                assert not any(data[14+length:-4])and len(data)==max(60,14+length)+4
                ports=(int.from_bytes(udp[:2],'big'),int.from_bytes(udp[2:4],'big'))
                if ports==(10001,10001):kind='RF'
                else:assert ports==(10000,42000)and n in [12,72];kind='PS'if n==12 else'HRT'
                payloads[kind].append(udp[8:])
            assert o==int(kind!='HRT')
            target=output/f'fault_frames/CASE_{case}_{index}.bin';atomic_bytes(target,data)
            frames.append(dict(kind=kind,wire=descriptor(target),start=starts[index],term=terms[index],mac_last_cycle=last_cycle))
        ps_outputs=[e['ascii']['value'].to_bytes(4,'little')for e in c['events']if e['kind']==1]
        hrt_outputs=[checked(e['pending_hrt']).read_bytes()[32:]for e in c['events']if e['kind']==2]
        rf_packets=[];rf_part=bytearray()
        for word,last,user in rout:
            rf_part.extend(word.to_bytes(8,'little'))
            if last:rf_packets.append(bytes(rf_part));rf_part.clear()
        assert payloads['HRT']==hrt_outputs and arp==1
        assert payloads['PS']==ps_outputs[:len(payloads['PS'])]
        assert payloads['RF']==rf_packets[:len(payloads['RF'])]
        assert f['admission_closed']==1 and f['hrt_enqueued']==int(case!=0)
        if fault_case:
            assert f['first_owner_fault']==2 and f['final_owner_fault']&2 and f['hrt_completed']==tx['hrt']==0
            assert f['injection']==f['first_term'if case==1 else'first_start']
            assert f['first_fault']>f['injection']
            assert not any(e['kind']==4 for e in c['events'])
            if case==2:
                late=next(e for e in c['events']if e['kind']==7);failure=next(e for e in c['events']if e['kind']==5)
                assert late['cycle']==f['first_term']>failure['cycle']and late['late_success_callback_probe_code']==-1
        else:
            assert not rf_part and len(payloads['PS'])==3 and len(payloads['RF'])==29
            assert f['final_owner_fault']==0 and tx['hrt']==int(case!=0)
            if case==0:
                assert tx['hold_cycles']>0 and counts['route_fault']==1 and c['ps_after_fault']==2
            else:
                cancel=next(e for e in c['events']if e['kind']==6);completion=next(e for e in c['events']if e['kind']==4)
                assert cancel['cycle']==f['cancel']<f['first_term']<completion['cycle']
                assert completion['after']==dict(faulted=1,pending=0,sequence=1)
        assert c['final']==dict(faulted=1,pending=0,sequence=int(case!=0))
        traces={p.name:descriptor(p)for p in work.glob(f'*_{case}.hex')}
        rows.append(dict(case=case,mode=inp['mode'],counts=counts,return_counts=ret,tx_counts=tx,fault_counts=f,mailbox_counts=mb,
            frames=frames,traces=traces,mac_input_partial_bytes=len(part),raw_partial_bytes=len(raw_partial),legacy_partial_bytes=len(legacy_partial),
            upload_input_accepted_words=counts['rf_inputs'],upload_output_words=len(rf_out),
            upload_buffered_words=counts['rf_inputs']-len(rf_out),upload_not_accepted_words=1553-counts['rf_inputs'],
            return_input_accepted_words=len(rin),return_output_words=len(rout),
            return_buffered_words=len(rin)-len(rout),return_not_accepted_words=113-len(rin),
            source_prefix_exact=True,wire_fcs_and_c_payloads_exact=True,
            submitted_hrt_digital_drain_verified=case in [3,4],graceful_axi_cancel_or_rf_stop_qualified=False))
        wire_count+=len(wire)
    atomic_json(output/'LEGACY_RETURN_FAULT_QA.json',dict(schema='HELIX_LEGACY_RETURN_FAULT_QA_V1',
        status='PASS_SAME_RUN_RETURN_FAULT_CANCEL_AND_RX_STALL',input=descriptor(root/'LEGACY_RETURN_FAULT_INPUT.json'),
        native=descriptor(root/'LEGACY_RETURN_FAULT_NATIVE_QA.json'),cases=rows,wire_frames=wire_count,
        execution_root=str(root.resolve()),saved_analysis_only=output!=root,
        execution_receipt=descriptor(root/'LEGACY_RX_RECEIPT.json')if output!=root else None,
        analysis_method=descriptor(__import__('pathlib').Path(__file__)),
        new_original_vhdl_writes=4,fresh_mailbox_callbacks=sum(len(c['mailbox_requests'])for c in native['cases']),
        mac_failure_feedback_constructed=True,cancel_scope='C_ACTOR_ONLY_SUBMITTED_TX_MAY_DRAIN_NOT_RF_STOP',
        physical_clock_reset_timing_or_25ms_qualified=False,continuous_throughput_qualified=False,
        actual_firmware_or_dma_integrated=False,new_fft_runs=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0,
        p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
