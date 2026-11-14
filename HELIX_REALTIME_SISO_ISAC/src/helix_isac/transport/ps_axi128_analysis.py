"""Independently project saved AXI128 beats onto Lite and actual CSR events."""
from collections import defaultdict
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes


def analyze(input_root,root):
    input_root=input_root.resolve();root=root.resolve()
    assert root.is_relative_to(PROJECT/'results') and root!=input_root
    root.mkdir(exist_ok=False)
    source=descriptor(Path(__file__));atomic_bytes(root/'METHOD.py',checked(source).read_bytes())
    pins=[descriptor(input_root/'RECEIPT.json'),descriptor(input_root/'QA.json')]
    failure=None;summary=None
    try:
        receipt=load(checked(pins[0]));qa=load(checked(pins[1]));assert receipt['status']=='PASS'
        base=load(checked(qa['test_mapping']))['test_only_base'];cases=[];counts=defaultdict(int)
        for case,trace_pin,meta_pin in zip(qa['cases'],qa['trace_files'],qa['count_files']):
            pins.extend([trace_pin,meta_pin]);checked(meta_pin);groups=defaultdict(list)
            for position,line in enumerate(checked(trace_pin).read_text().splitlines()):
                side,job,kind,address,data,aux,identity=line.split()
                assert side in ['P','L','T0','T1'] and kind in ['AW','W','B','AR','R']
                groups[int(job)].append(dict(side=side,kind=kind,address=int(address,16),data=int(data,16),aux=int(aux,16),identity=int(identity,16),position=position))
            assert sorted(groups)==list(range(1,case['jobs']+1));jobs=[]
            for job,rows in sorted(groups.items()):
                def events(side,kind):return [r for r in rows if r['side']==side and r['kind']==kind]
                p_aw=events('P','AW');p_ar=events('P','AR');write=bool(p_aw)
                assert len(p_aw)+len(p_ar)==1
                address=(p_aw or p_ar)[0];size=address['aux']&7;beats=(address['aux']>>3)+1
                assert size in [2,4] and address['address']%(1<<size)==0
                words=(1<<size)//4;expected=[address['address']+b*(1<<size)+4*w for b in range(beats) for w in range(words)]
                lar=events('L','AW' if write else 'AR');assert [r['address'] for r in lar]==expected
                aborted=case['case']==5 and job==1
                if aborted:
                    assert not write and len(lar)==1 and address['identity']==0x9333
                    assert not events('P','R') and not events('L','R') and not any(r['side'].startswith('T') for r in rows)
                    counts['explicit_ps_reset_aborted_jobs']+=1
                    jobs.append(dict(job=job,kind='READ',status='EXPLICIT_PS_RESET_ABORT_NO_COMPLETION',address=address['address'],identity=address['identity']))
                    continue
                lr=events('L','B' if write else 'R');assert len(lr)==len(expected)
                if write:
                    pw=events('P','W');pb=events('P','B');lw=events('L','W')
                    assert len(pw)==len(pb)==beats==1 and len(lw)==len(expected)
                    assert pb[0]['identity']==address['identity'] and pb[0]['aux']==max(r['aux'] for r in lr)
                    for index,(absolute,r) in enumerate(zip(expected,lw)):
                        lane=(absolute&15)//4;strobe=(pw[0]['aux']>>(lane*4))&15;value=(pw[0]['data']>>(lane*32))&0xffffffff
                        mask=sum(255<<(8*b) for b in range(4) if strobe&(1<<b))
                        assert r['aux']==strobe and (r['data']^value)&mask==0
                    counts['source_write_jobs']+=1;counts['source_b_beats']+=1
                else:
                    pr=events('P','R');assert len(pr)==beats
                    for b,r in enumerate(pr):
                        group=lr[b*words:(b+1)*words]
                        assert r['identity']==address['identity'] and r['aux']&3==max(q['aux'] for q in group)
                        assert bool(r['aux']&4)==(b==beats-1) and max(q['position'] for q in group)<r['position']
                        if size==4:assert r['data']==sum(q['data']<<(32*i) for i,q in enumerate(group))
                        else:assert (r['data']>>(((expected[b]&15)//4)*32))&0xffffffff==group[0]['data']
                    counts['source_read_jobs_completed']+=1;counts['source_r_beats']+=beats
                # Pair within the one-outstanding Lite actor. Range rejection
                # and warm-lifetime rejection have no target handshake.
                targets=[r for r in rows if r['side'].startswith('T')]
                accepted=[a for a in expected if base<=a<base+8192] if case['bridge_faults']==0 else []
                ta=[r for r in targets if r['kind']==('AW' if write else 'AR')]
                tr=[r for r in targets if r['kind']==('B' if write else 'R')]
                assert [(r['side'],r['address']) for r in ta]==[('T'+str((a-base)//4096),(a-base)%4096) for a in accepted]
                assert len(tr)==len(accepted)
                if accepted:
                    assert accepted==expected and [r['aux'] for r in tr]==[r['aux'] for r in lr]
                    if write:
                        tw=[r for r in targets if r['kind']=='W'];assert len(tw)==len(expected)
                        assert [(r['data'],r['aux']) for r in tw]==[(r['data'],r['aux']) for r in lw]
                        counts['target_write_transactions']+=len(tw)
                        counts['target_nonzero_strobe_transactions']+=sum(r['aux']!=0 for r in tw)
                        counts['target_zero_strobe_noops']+=sum(r['aux']==0 for r in tw)
                        counts['target_slverr_writes']+=sum(r['aux']==2 for r in tr)
                    else:
                        assert [r['data'] for r in tr]==[r['data'] for r in lr]
                        counts['target_read_transactions']+=len(tr)
                else:
                    assert not targets
                    counts['lite_decode_or_lifetime_rejections']+=len(lr)
                jobs.append(dict(job=job,kind='WRITE' if write else 'READ',status='COMPLETE',address=address['address'],identity=address['identity'],
                    size_bytes=1<<size,source_beats=beats,lite_addresses=expected,lite_responses=[r['aux'] for r in lr],target_transactions=len(accepted)))
                counts['completed_jobs']+=1
            cases.append(dict(case=case['case'],jobs=jobs,trace=trace_pin,metadata=meta_pin))
        assert counts['completed_jobs']==32 and counts['explicit_ps_reset_aborted_jobs']==1
        assert (counts['source_write_jobs'],counts['source_read_jobs_completed'],counts['source_b_beats'],counts['source_r_beats'])==(12,20,12,24)
        assert (counts['target_write_transactions'],counts['target_read_transactions'],counts['target_nonzero_strobe_transactions'],counts['target_zero_strobe_noops'],counts['target_slverr_writes'])==(14,24,12,2,1)
        for pin in pins:checked(pin)
        checked(source)
        summary=dict(schema='HELIX_PS_AXI128_SAVED_TRACE_ANALYSIS_V1',status='PASS_SOURCE_LITE_TARGET_BYTE_LANE_AND_ID_PROJECTION',
            cases=cases,counts=dict(counts),test_only_base=base,source_inputs=pins,method=descriptor(root/'METHOD.py'),
            source_identity_is_actual_axi_id=True,target_identity_uses_single_lite_actor=True,
            narrow_unused_rdata_bytes_compared=False,saved_trace_only=True,new_experiments=0,
            physical_base_assigned=False,formal_soc_mounted=False,hardware_accessed=False,rf_operations=0)
        atomic_json(root/'ANALYSIS.json',summary)
    except BaseException as error:failure=f'{type(error).__name__}: {error}'
    finally:
        atomic_json(root/'RECEIPT.json',dict(status='FAILED' if failure else 'PASS',failure=failure,method=descriptor(root/'METHOD.py'),inputs=pins,
            analysis=descriptor(root/'ANALYSIS.json') if summary else None,saved_trace_only=True,hardware_accessed=False,rf_operations=0))
    if failure:raise RuntimeError(failure)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--root',type=Path,required=True)
    a=p.parse_args();analyze(a.input,a.root)
