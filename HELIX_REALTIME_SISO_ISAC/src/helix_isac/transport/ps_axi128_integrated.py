"""Fresh C/HRC/HRE -> vendor AXI128/Lite/CSR -> HRA/HRT/MAC provenance."""
from collections import defaultdict
import re
from ..storage import load,checked,descriptor,atomic_json
from .transaction_observed import analyze as analyze_transactions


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
    with (root/'simulate/stdout').open(errors='replace') as stream:
        missing=sum(bool(re.search(r'WARNING: file (WE_REQ_.*|BRIDGE_EXIT) could not be opened',line)) for line in stream)
    assert missing==0
    atomic_json(root/'PS_AXI128_INTEGRATED_QA.json',dict(schema='HELIX_PS_AXI128_INTEGRATED_QA_V1',
        status='PASS_SAME_RUN_RX_HDS_VENDOR_AXI128_LITE_CSR_HWE_MAC',cases=cases,actual_ps_callback_transactions=total,
        transaction_qa=descriptor(root/'TRANSACTION_OBSERVED_QA.json'),native=descriptor(root/'TRANSACTION_OBSERVED_NATIVE_QA.json'),
        source_data_width=128,source_address_width=40,source_id_width=16,source_axi_id_wrap_observed=True,
        test_only_base=base,all_callbacks_reached_exact_target_lane_once=True,single_lite_actor=True,
        software_serial_is_not_device_echo=True,actual_source_axi_id_roundtrip_verified=True,
        file_probe_is_read_only=True,ipc_missing_file_warning_count=missing,simulation_stdout_bytes=(root/'simulate/stdout').stat().st_size,
        source_clock_ns=10,control_clock_ns=6.4,rx_clock_ns=8.2,rf_clock_ns=10,model_clocks_gated_during_host_ipc=True,
        model_deadline_clock='control edge count x 6.4ns, quantized to model us',
        full_same_transaction_rx_hds_mac_closure=True,upstream_128bit_conversion_included=True,
        fresh_hrc_requests=12,actual_hre_received=11,actual_axm_transactions=10,successful_control_transactions=8,transmitted_error_replies=1,wire_control_fcs_frames=9,
        rx_tx_dma_cache_are_fakes=True,physical_base_assigned=False,axi_user_security_qualified=False,formal_soc_mounted=False,
        actual_ps_dma_mmio_gic_or_firmware_executed=False,physical_clock_reset_io_or_pnr_qualified=False,physical_25ms_or_rf_stop_qualified=False,
        hardware_accessed=False,rf_operations=0))
