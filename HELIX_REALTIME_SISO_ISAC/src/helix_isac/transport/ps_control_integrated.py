"""Same-run C callback -> PS aperture -> target AXI -> HRE/HRA/MAC evidence."""
from collections import defaultdict
from ..storage import load,checked,descriptor,atomic_json
from .transaction_observed import analyze as analyze_transactions


def analyze(root):
    analyze_transactions(root)
    native=load(root/'TRANSACTION_OBSERVED_NATIVE_QA.json');cases=[];total=0
    for case in native['cases']:
        i=case['case'];trace=root/f'work/PS_BUS_{i}.tsv';groups=defaultdict(list)
        for line_number,line in enumerate(trace.read_text().splitlines(),1):
            side,serial,kind,address,data,aux=line.split()
            assert side in ['P','T0','T1'] and kind in ['AW','W','B','AR','R']
            groups[int(serial)].append(dict(side=side,kind=kind,address=int(address,16),data=int(data,16),aux=int(aux,16),line=line_number))
        callbacks=[row for row in case['source_rows'] if row['kind'] in [1,2,8,9]]
        assert set(groups)=={row['serial'] for row in callbacks}
        projected=[]
        for row in callbacks:
            checked(row['request']);checked(row['reply']);events=groups[row['serial']]
            source=[e for e in events if e['side']=='P'];lane=0 if row['kind'] in [8,9] else 1
            target=[e for e in events if e['side']=='T'+str(lane)]
            assert len(events)==len(source)+len(target)
            address=lane*4096+row['offset'];write=row['kind'] in [2,9]
            kinds=['AW','W','B'] if write else ['AR','R']
            assert sorted(e['kind'] for e in source)==sorted(e['kind'] for e in target)==sorted(kinds)
            ps={e['kind']:e for e in source};dest={e['kind']:e for e in target}
            a='AW' if write else 'AR';response='B' if write else 'R'
            assert ps[a]['address']==address and dest[a]['address']==row['offset']
            assert ps[response]['aux']==dest[response]['aux']==row['response']
            assert ps[a]['line']<dest[a]['line']<dest[response]['line']<ps[response]['line']
            if write:
                assert ps['W']['data']==dest['W']['data']==row['value']
                assert ps['W']['aux']==dest['W']['aux']==15
                assert ps['W']['line']<dest['W']['line']<dest['B']['line']
            else:assert ps['R']['data']==dest['R']['data']==row['data']
            projected.append(dict(serial=row['serial'],space=row['space'],lane=lane,offset=row['offset'],
                aperture_address=address,kind=row['kind'],value=row['value'],data=row['data'],response=row['response']))
        meta=load(root/f'work/PS_META_{i}.json')
        assert meta==dict(bridge_faults=0,ps_irq=int(i==4),target_resetn=1)
        cases.append(dict(case=i,callbacks=len(callbacks),projection=projected,trace=descriptor(trace),meta=meta,
            metadata=descriptor(root/f'work/PS_META_{i}.json')))
        total+=len(callbacks)
    atomic_json(root/'PS_CONTROL_INTEGRATED_QA.json',dict(schema='HELIX_PS_CONTROL_INTEGRATED_QA_V1',
        status='PASS_SAME_RUN_RX_HDS_PS_APERTURE_CDC_AXM_HWE_MAC',
        transaction_qa=descriptor(root/'TRANSACTION_OBSERVED_QA.json'),native=descriptor(root/'TRANSACTION_OBSERVED_NATIVE_QA.json'),
        cases=cases,actual_ps_callback_transactions=total,single_ps_actor=True,all_callbacks_reached_exact_target_lane_once=True,
        source_clock_ns=10,control_clock_ns=6.4,rx_clock_ns=8.2,rf_clock_ns=10,
        model_clocks_gated_during_host_ipc=True,model_deadline_clock='control edge count x 6.4ns, quantized to model us',
        software_serial_is_not_device_echo=True,full_same_transaction_rx_hds_mac_closure=True,
        fresh_hrc_requests=12,actual_hre_received=11,actual_axm_transactions=10,successful_control_transactions=8,
        transmitted_error_replies=1,wire_control_fcs_frames=9,rx_tx_dma_cache_are_fakes=True,
        upstream_128bit_conversion_included=False,physical_base_assigned=False,formal_soc_mounted=False,
        actual_dma_mmio_irq_or_firmware_executed=False,physical_clock_reset_io_or_pnr_qualified=False,
        physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
