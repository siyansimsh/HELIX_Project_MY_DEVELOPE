"""Analyze fresh full RX/HRE/HDS/AXM/HWE/MAC identity and failure evidence."""
from ..storage import load,checked,descriptor,atomic_json
from .platform_mac import decode_xgmii
from .full_path import sum16
import zlib


def analyze(root):
    n=load(root/'TRANSACTION_OBSERVED_NATIVE_QA.json');assert n['saved_requests_used'] is False and n['saved_axi_responses_used'] is False
    cases=[];all_targets=[];wire_count=0
    for case in n['cases']:
        i=case['case'];c=load(root/f'work/JOINT_COUNTS_{i}.json')
        frames,starts,terms=decode_xgmii((root/f'work/JOINT_MAC_{i}.hex').read_text().splitlines())
        sent=[j for j in case['jobs'] if j['wire_reply']];assert len(frames)==len(sent)==(8 if i==0 else 1 if i==2 else 0)
        for packet,job in zip(frames,sent):
            assert packet[-4:]==zlib.crc32(packet[:-4]).to_bytes(4,'little')
            ip=packet[14:];length=int.from_bytes(ip[2:4],'big');udp=ip[20:length]
            assert sum16(ip[:20])==65535 and sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp)==65535
            assert packet[42:-4]==checked(job['packed']).read_bytes()[32:]
        targets=[r.split() for r in (root/f'work/JOINT_TARGET_{i}.tsv').read_text().splitlines()]
        expected=[j for j in case['jobs'] if j['control_dispatched']]
        assert len(targets)==len(expected)==(8 if i==0 else 1 if i in [2,4] else 0)
        for row,job in zip(targets,expected):
            fields=checked(job['request']).read_bytes()
            op=int.from_bytes(fields[6:8],'little');window=int.from_bytes(fields[32:36],'little');offset=int.from_bytes(fields[36:40],'little')
            assert row[:4]==['R' if op==1 else 'B',str(job['job']),str(window),str(offset)]
            assert int(row[4],16)==(job['hra_data'] if op==1 else int.from_bytes(fields[40:44],'little'))
            assert int(row[5])==job['hra_axi']==(2 if i==2 else 0)
            all_targets.append(dict(case=i,job=job['job'],kind=row[0],tag=int(row[1]),window=window,offset=offset,data=int(row[4],16),response=int(row[5])))
        for job in case['jobs']:
            request=checked(job['request']).read_bytes();accepted_path=root/f'work/JOINT_ACCEPT_{i}_{job["job"]}.hex'
            rows=[r.split() for r in accepted_path.read_text().splitlines()]
            accepted=b''.join(int(r[1],16).to_bytes(8,'little') for r in rows)
            if job['hre_received']:
                env=checked(job['envelope']).read_bytes()
                assert env[32:]==request and int.from_bytes(env[8:16],'little')==job['job']
                raw=b''.join(int(x,16).to_bytes(8,'little') for x in checked(job['actual_hre_words']).read_text().split())
                assert raw==env
            if job['control_dispatched']:
                packed=checked(job['packed']).read_bytes();assert accepted==(packed[:88] if i==4 else packed)
                attempt=root/f'work/JOINT_ATTEMPT_{i}_{job["job"]}.hex'
                attempted=b''.join(int(x,16).to_bytes(8,'little') for x in attempt.read_text().split())
                assert attempted==(packed[:-8]+(int.from_bytes(packed[-8:],'little')^1).to_bytes(8,'little') if i==4 else packed)
                segment=case['source_rows'][job['first_row']-1:job['last_row']]
                reads=[r for r in segment if r['kind']==1 and 512<=r['offset']<608]
                assert len(reads)==24 and all(r['dma_start_count']==r['tx_cache_prepare_count']==job['job']-1 for r in reads)
                ack=[r for r in segment if (r['kind'],r['offset'],r['value'])==(2,32,5)]
                assert len(ack)==int(i!=4)
                if ack:assert ack[0]['ack_owner_state']==[1,job['job']-1,0]
            else:assert accepted==b''
            job['accepted_hrt']=descriptor(accepted_path)
        assert c['axm_accepted']==len(expected)
        if i==0:
            assert (c['jobs'],c['envelopes'],c['accepted'],c['completed'],c['retired'],c['sealed'])==(8,8,8,8,8,1)
            assert c['cp']==176|(144<<9)|(14<<18) and c['bins']==153|(1894<<12)
            assert (c['original_writes'],c['original_reads'])==(2,3)
        if i==1:assert c['envelopes']==0 and c['rejected']==1 and c['axm_accepted']==c['completed']==0
        if i==2:assert c['envelopes']==c['completed']==c['retired']==1 and case['supervisor']['hct_fault']==1
        if i==3:assert c['envelopes']==1 and c['axm_accepted']==c['completed']==0
        if i==4:assert c['original_writes']==1 and c['completed']==c['retired']==0 and c['dma_beats']==11 and c['fatal']&64
        wire_count+=len(frames)
        cases.append(dict(case=i,counts=c,jobs=case['jobs'],wire_frames=len(frames),wire=descriptor(root/f'work/JOINT_MAC_{i}.hex'),target_completions=descriptor(root/f'work/JOINT_TARGET_{i}.tsv')))
    assert wire_count==9 and len(all_targets)==10
    atomic_json(root/'TRANSACTION_OBSERVED_QA.json',dict(status='PASS_SAME_TRANSACTION_RX_HRE_HDS_ACTUAL_AXM_HWE_MAC',cases=cases,target_completions=all_targets,
        fresh_hrc_requests=12,actual_hre_received=11,actual_axm_transactions=10,successful_control_transactions=8,transmitted_error_replies=1,
        wire_control_fcs_frames=9,original_vhdl_writes=3,original_vhdl_reads=3,actual_same_transaction_identity_verified=True,
        saved_request_or_axi_response_used=False,rx_tx_dma_cache_are_fakes=True,actual_mmio_irq_or_firmware_integrated=False,
        new_fft_datapath_executions=0,new_cb_tb_crc_evaluations=0,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
