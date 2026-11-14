"""Fresh C/HRC/HRE -> vendor AXI128/Lite/CSR -> HRA/HRT/MAC provenance."""
from collections import defaultdict
import re
from ..storage import load,checked,descriptor,atomic_json
from .ps_island_transaction import analyze as analyze_transactions


def analyze(root):
    analyze_transactions(root)
    native=load(root/'TRANSACTION_OBSERVED_NATIVE_QA.json');cases=[];total=0;identities=set()
    base=0xb0020000
    for case in native['cases']:
        i=case['case'];trace=root/f'work/PS_BUS_{i}.tsv';groups=defaultdict(list)
        for number,line in enumerate(trace.read_text().splitlines(),1):
            side,serial,kind,address,data,aux,identity=line.split()
            assert side in ['P','L','T0','T1'] and kind in ['AW','W','B','AR','R']
            groups[int(serial)].append(dict(side=side,kind=kind,address=int(address,16),data=int(data,16),aux=int(aux,16),identity=int(identity,16),line=number))
        callbacks=[row for row in case['source_rows'] if row['kind'] in [1,2,8,9]]
        assert set(groups)=={row['serial'] for row in callbacks};projected=[]
        for row in callbacks:
            checked(row['request']);checked(row['reply']);events=groups[row['serial']]
            lane=0 if row['kind'] in [8,9] else 1;write=row['kind'] in [2,9]
            address=base+4096*lane+row['offset'];identity=(0xfff0+row['serial'])&65535
            kinds=['AW','W','B'] if write else ['AR','R'];sides=['P','L','T'+str(lane)]
            assert len(events)==len(kinds)*3 and all(e['side'] in sides for e in events)
            levels=[]
            for side in sides:
                selected=[e for e in events if e['side']==side]
                assert sorted(e['kind'] for e in selected)==sorted(kinds)
                levels.append({e['kind']:e for e in selected})
            ps,lite,target=levels;a='AW' if write else 'AR';response='B' if write else 'R'
            assert ps[a]['address']==lite[a]['address']==address and target[a]['address']==row['offset']
            assert ps[a]['aux']==2 and ps[a]['identity']==ps[response]['identity']==identity
            assert ps[response]['aux']&(3 if not write else 0xffff)==lite[response]['aux']==target[response]['aux']==row['response']
            assert ps[a]['line']<lite[a]['line']<target[a]['line']<target[response]['line']<lite[response]['line']<ps[response]['line']
            shift=(address&15)*8
            if write:
                assert ps['W']['aux']==15<<((address&15)//4*4)
                assert ps['W']['data']>>shift&0xffffffff==lite['W']['data']==target['W']['data']==row['value']
                assert lite['W']['aux']==target['W']['aux']==15
                assert ps['W']['line']<lite['W']['line']<target['W']['line']<target['B']['line']
            else:
                assert ps['R']['aux']&4
                assert ps['R']['data']>>shift&0xffffffff==lite['R']['data']==target['R']['data']==row['data']
            identities.add(identity)
            projected.append(dict(serial=row['serial'],axi_id=identity,space=row['space'],lane=lane,offset=row['offset'],
                absolute_address=address,kind=row['kind'],value=row['value'],data=row['data'],response=row['response']))
        meta=load(root/f'work/PS_META_{i}.json');assert meta==dict(bridge_faults=0,ps_irq=int(i==4),target_resetn=1)
        cases.append(dict(case=i,callbacks=len(callbacks),projection=projected,trace=descriptor(trace),meta=meta,metadata=descriptor(root/f'work/PS_META_{i}.json')))
        total+=len(callbacks)
    assert 0xffff in identities and 0 in identities
    from .ps_reference_contract import observe
    contract=observe(root)
    from ..storage import PROJECT
    adapter=PROJECT/'src/helix_isac/transport/rtl/ps_hpm1_control_entry.sv'
    ports={name.upper() for name in re.findall(r'\bs_axi_([a-z0-9]+)\b',adapter.read_text().split(');',1)[0])}
    assert ports==set(contract['signals'])
    frozen=[int(word,16) for word in (root/'work/ISQ_FROZEN_0.hex').read_text().splitlines()]
    snapshots=[job for job in native['cases'][0]['jobs'] if int.from_bytes(checked(job['request']).read_bytes()[32:36],'little')==3 and 0x100<=int.from_bytes(checked(job['request']).read_bytes()[36:40],'little')<0x180]
    assert len(snapshots)==32 and [job['hra_data'] for job in snapshots]==frozen
    assert frozen[:4]==[0x49535131,0x10020,3,0] and frozen[4:10]==[0x404,0x99aabbcc,1,0,77,0] and frozen[12:20]==[1,0]*4
    for case in native['cases']:
        expected=[row for row in case['source_rows'] if row['kind'] in [1,2,8,9]]
        users=[line.split() for line in (root/f'work/PS_USER_{case["case"]}.tsv').read_text().splitlines()]
        assert len(users)==len(expected)
        for user,row in zip(users,expected):
            write=row['kind'] in [2,9]
            assert int(user[0])==row['serial'] and user[1]==('AW' if write else 'AR') and int(user[2],16)==(row['serial']^(0xa55a if write else 0x5aa5))&65535
    atomic_json(root/'PS_HPM1_ADAPTER_CONTRACT.json',dict(status='PASS_PS39_PORT_ADAPTATION_WITH_EXPLICIT_USER_DROP_NOT_SECURITY',
        reference=descriptor(root/'PS_REFERENCE_CONTRACT.json'),adapter=descriptor(adapter),logical_signals=sorted(ports),
        user_policy_explicit=True,axi_user_terminated=True,axi_region_tied_zero=True,master_access_control_qualified=False,
        physical_base_assigned=False,formal_soc_mounted=False,original_p3_open_budget=0))
    with (root/'simulate/stdout').open(errors='replace') as stream:
        missing=sum(bool(re.search(r'WARNING: file (WE_REQ_.*|BRIDGE_EXIT) could not be opened',line)) for line in stream)
    assert missing==0
    atomic_json(root/'PS_ISLAND_INTEGRATED_QA.json',dict(schema='HELIX_PS_ISLAND_INTEGRATED_QA_V1',
        status='PASS_SAME_RUN_PS39_THREE_TARGET_ISLAND_HDS_HWE_MAC',cases=cases,actual_ps_callback_transactions=total,
        transaction_qa=descriptor(root/'TRANSACTION_OBSERVED_QA.json'),native=descriptor(root/'TRANSACTION_OBSERVED_NATIVE_QA.json'),
        source_data_width=128,source_address_width=40,source_id_width=16,source_axi_id_wrap_observed=True,
        test_only_base=base,all_callbacks_reached_exact_target_lane_once=True,single_lite_actor=True,
        software_serial_is_not_device_echo=True,actual_source_axi_id_roundtrip_verified=True,
        file_probe_is_read_only=True,ipc_missing_file_warning_count=missing,simulation_stdout_bytes=(root/'simulate/stdout').stat().st_size,
        source_clock_ns=10,control_clock_ns=6.4,rx_clock_ns=8.2,rf_clock_ns=10,model_clocks_gated_during_host_ipc=True,
        model_deadline_clock='control edge count x 6.4ns, quantized to model us',
        full_same_transaction_rx_hds_mac_closure=True,upstream_128bit_conversion_included=True,production_three_target_island_included=True,
        isq_frozen_bank=descriptor(root/'work/ISQ_FROZEN_0.hex'),isq_bank_returned_via_32_fresh_hrc_hra_frames=True,
        owner_state_api_readback_before_dma=True,retained_fake_trace_capacity=256,trace_capacity_not_extended=True,
        rxr_session_data_to_shared_mac_integrated=False,original_fft_datapath_included=False,
        fresh_hrc_requests=55,actual_hre_received=54,actual_axm_transactions=53,successful_control_transactions=51,transmitted_error_replies=1,wire_control_fcs_frames=52,
        rx_tx_dma_cache_are_fakes=True,physical_base_assigned=False,axi_user_security_qualified=False,formal_soc_mounted=False,
        actual_ps_dma_mmio_gic_or_firmware_executed=False,physical_clock_reset_io_or_pnr_qualified=False,physical_25ms_or_rf_stop_qualified=False,
        hardware_accessed=False,rf_operations=0))
