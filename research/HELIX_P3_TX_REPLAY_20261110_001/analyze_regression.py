#!/usr/bin/env python3
"""P3 offline checks using the unmodified, pinned E2 numerical/trace methods."""
import argparse
import bisect
import concurrent.futures
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import time

import numpy as np

HERE=Path(__file__).resolve().parent
E2=HERE.parents[1]/'research/HELIX_E1_RX_ATTENUATION_E2_TX_GAP_20261107_001/e2'
ANALYZER_PIN='f845598d2e6d7121b5600e38c01ec08ec5fd50b6aa3dc2543f00b863389ce5e4'


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def save(p,obj):
    with p.open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')


def module():
    assert sha(E2/'analyze.py')==ANALYZER_PIN
    spec=importlib.util.spec_from_file_location('sealed_e2_analyzer',E2/'analyze.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def arm_path(name):
    if name=='original_S3':return HERE/'original/runs/S3'
    return HERE/('fixed_drain' if name=='S3' else 'fixed')/'runs'/name


def processing_boundaries(mod,path,stim):
    """Use the actual ordered grid release and serializer TLAST/tail events.

    A source may start its next frame while the preceding FIR tail is still
    playing.  Never split that tail at the next source start.  Require the
    previous output to end before the following grid release; if these stages
    truly overlap, fail rather than guess transaction ownership.
    """
    releases=[]
    for ordinal,r in enumerate(mod.records(path/'reservation.csv')):
        if r['reset']=='0' and r['output_valid']==r['output_ready']=='1' and int(r['release_count'])==0:
            releases.append(ordinal)
    lasts=[];tail_ends=[];triggers=[];pending=None
    for r in mod.records(path/'upsample.csv'):
        if r['reset']=='1':continue
        cycle=int(r['cycle'])
        if r['triggerout']=='1':triggers.append(cycle)
        if r['last']=='1':
            assert pending is None, ('serializer TLAST before previous tail ended',cycle)
            assert r['output_valid']=='1', ('no valid output at serializer TLAST',cycle)
            lasts.append(cycle);pending=cycle
        elif pending is not None and cycle>pending and r['output_valid']=='0':
            tail_ends.append(cycle-1);pending=None
    assert len(releases)==len(triggers)==len(lasts)==len(tail_ends)==6, \
        ('missing or extra frame event',releases,triggers,lasts,tail_ends)
    edges=[stim['slot_start_udp_cycles'][0]*mod.UDP_PS]
    details=[]
    for i in range(6):
        assert releases[i]<triggers[i]<=lasts[i]<=tail_ends[i], ('event order',i,releases[i],triggers[i],lasts[i],tail_ends[i])
        if i<5:
            assert tail_ends[i]<releases[i+1], ('inter-stage overlap: ownership needs explicit stage markers',i,tail_ends[i],releases[i+1])
            source_ps=stim['slot_start_udp_cycles'][i+1]*mod.UDP_PS
            tail_ps=mod.RF_FIRST_PS+tail_ends[i]*mod.RF_PS
            edge=(mod.RF_FIRST_PS+(tail_ends[i]+1)*mod.RF_PS if tail_ps>=source_ps else source_ps)
            assert edge<=mod.RF_FIRST_PS+releases[i+1]*mod.RF_PS
            edges.append(edge)
            details.append(dict(previous_slot=i,next_slot=i+1,previous_tail_end_cycle=tail_ends[i],
                next_grid_release_cycle=releases[i+1],next_source_start_ps=source_ps,
                processing_boundary_ps=edge,moved_after_source_start=tail_ps>=source_ps))
    return dict(boundaries_ps=edges,grid_release_cycles=releases,serializer_trigger_cycles=triggers,
                serializer_last_cycles=lasts,output_tail_end_cycles=tail_ends,transitions=details,
                rule='When previous frame overlaps next source start, boundary follows observed serializer TLAST and output tail and precedes next observed grid release; no sample search or expected shift')


def reservation_check(mod,path,stop):
    # Observer emits exactly one row per RF edge. Derive its edge from row ordinal,
    # not the shared SV rfcycle variable whose blocking update is scheduler-ordered.
    slots=[dict(accepted=0,released=0,commits=0,fault_rows=0,first_accept=None,
                last_accept=None,first_release=None,last_release=None,
                max_collection_age=0,violations=[]) for _ in range(6)]
    n=0;write_slot=0;read_slot=0
    for ordinal,r in enumerate(mod.records(path/'reservation.csv')):
        n+=1
        assert int(r['cycle']) in (ordinal,ordinal+1), (ordinal,r['cycle'])
        if r['reset']=='1':continue
        active=min(read_slot if r['committed']=='1' else write_slot,5)
        if r['fault']=='1':slots[active]['fault_rows']+=1
        slots[active]['max_collection_age']=max(slots[active]['max_collection_age'],int(r['collect_age']))
        if r['input_valid']=='1' and r['input_ready']=='1':
            assert write_slot<6, ('extra grid input frame',ordinal)
            x=slots[write_slot]
            if x['first_accept'] is None:x['first_accept']=ordinal
            x['accepted']+=1;x['last_accept']=ordinal
            if r['input_last']=='1':
                x['commits']+=1
                if x['accepted']!=12180:x['violations'].append('wrong_input_tlast_length')
                write_slot+=1
        if r['output_valid']=='1':
            assert read_slot<6, ('extra grid output frame',ordinal)
            x=slots[read_slot]
            if r['committed']!='1' or int(r['collect_count'])!=12180 or x['accepted']!=12180:
                x['violations'].append('release_before_full_reservation')
        if r['output_valid']=='1' and r['output_ready']=='1':
            x=slots[read_slot]
            if x['first_release'] is None:x['first_release']=ordinal
            if int(r['release_count'])!=x['released']:x['violations'].append('release_counter_mismatch')
            x['released']+=1;x['last_release']=ordinal
            if (r['output_last']=='1') != (x['released']==12180):x['violations'].append('output_tlast_length')
            if r['output_last']=='1':read_slot+=1
    # TB increments cycle then finishes at (stop-1)*UDP_PS + UDP_PS/2.
    expected=(stop*mod.UDP_PS-mod.UDP_PS//2-mod.RF_FIRST_PS)//mod.RF_PS+1
    assert n==expected,(n,expected)
    assert write_slot==read_slot==6,(write_slot,read_slot)
    for x in slots:
        x['pass']=(x['accepted']==x['released']==12180 and x['commits']==1 and
                   not x['fault_rows'] and not x['violations'] and x['first_release']>x['last_accept'])
    return dict(row_count=n,cycle_definition='RF edge ordinal from reset; CSV shared rfcycle allowed current/next value',slots=slots)


def guard_check(mod,path):
    slots=[dict(actual_empty_reads=0,sticky_fault_rows=0,first_fault_cycle=None) for _ in range(6)]
    for r in mod.records(path/'upsample.csv'):
        cycle=int(r['cycle']);s=mod.slot_index(mod.RF_FIRST_PS+cycle*mod.RF_PS)
        if s is None or r['reset']=='1':continue
        x=slots[s]
        x['actual_empty_reads']+=int(r['actual_fifo_rd']=='1' and r['input_fifo_empty']=='1')
        if r['starvation_fault']=='1':
            x['sticky_fault_rows']+=1
            if x['first_fault_cycle'] is None:x['first_fault_cycle']=cycle
    for x in slots:x['pass']=x['actual_empty_reads']==x['sticky_fault_rows']==0
    return slots


def analyze(name):
    mod=module();path=arm_path(name)
    assert 'status=COMPLETE' in (path/'receipts/simulation.txt').read_text()
    stim=json.loads((path/'STIMULUS.json').read_text());stop=stim['stop_udp_cycle']
    # Only the last observation window may extend; all six source starts remain E2.
    assert stim['slot_start_udp_cycles']==[500+150000*i for i in range(6)]
    def source_slot_index(t):
        if not 500*6400<=t<stop*6400:return None
        return min(int((t-500*6400)//(150000*6400)),5)
    ownership=processing_boundaries(mod,path,stim) if name!='original_S3' else None
    def processing_slot_index(t):
        if not 500*6400<=t<stop*6400:return None
        return bisect.bisect_right(ownership['boundaries_ps'],t)-1
    mod.slot_index=processing_slot_index if ownership else source_slot_index
    begin=time.time()
    samples,events,violations,full,unknown,dac,binding=mod.read_arm(path)
    fixtures=[];fixture_identity=json.loads((HERE/'fixtures/IDENTITY.json').read_text())['fixtures']
    for label in mod.NAMES:
        f=HERE/'fixtures'/f'{label}.bin';assert sha(f)==fixture_identity[label]['sha256']
        a=np.fromfile(f,dtype='<i2').reshape(-1,4).astype(np.int64)
        fixtures.append((a[:,:2]+1j*a[:,2:]).reshape(14,1740))
    checks=mod.numerical(samples,fixtures,mod.load_helper())
    mod.slot_index=source_slot_index
    udp=mod.udp_summary(path,stim)
    old0=json.loads((E2/'analysis/S0.json').read_text())
    old3=json.loads((E2/'analysis/S3.json').read_text())
    reservation=reservation_check(mod,path,stop) if name!='original_S3' else None
    mod.slot_index=processing_slot_index if ownership else source_slot_index
    guard=guard_check(mod,path) if name!='original_S3' else None
    rows=[]
    for i,s in enumerate(samples):
        stages={k:v.summary() for k,v in s.items()}
        for k,n in mod.STAGES.items():
            stages[k]['expected_complex_samples']=n
            stages[k]['count_exact']=stages[k]['complex_samples']==n
        fingerprints={k:(v['known_value_sha256']==old0['slots'][i]['stages'][k]['known_value_sha256'] and
                         v['complex_samples']==old0['slots'][i]['stages'][k]['complex_samples']) for k,v in stages.items()}
        source_ok=(udp[i]['source_shape_pass'] and udp[i]['fragmenter_shape_pass'] and
            udp[i]['source_sha256']==udp[i]['fragmenter_sha256']==fixture_identity[mod.NAMES[i]]['sha256'])
        cadence={}
        for stage in ('fir_input','fir_output'):
            cycles=np.asarray(s[stage].cycles,dtype=np.int64)
            # FIR input accepts one complex sample every 4 RF clocks; output packs 2/clock.
            expected_offset=(np.arange(len(cycles))*4 if stage=='fir_input' else np.arange(len(cycles))//2)
            ok=bool(len(cycles) and np.array_equal(cycles-cycles[0],expected_offset))
            cadence[stage]=dict(pass_regular=ok,first_cycle=int(cycles[0]) if len(cycles) else None,
                                last_cycle=int(cycles[-1]) if len(cycles) else None,
                                definition='Relative to first actual handshake; no content shift or offset search',
                                expected_step='4 RF clocks/complex' if stage=='fir_input' else '2 complex/RF clock')
        tests=dict(source_identity=source_ok,
             count=all(v['count_exact'] for v in stages.values()),
             numerical=all(v['status']=='PASS' for v in checks[i].values()),
             same_content_as_original_S0=all(fingerprints.values()),
             empty_read=all(v.count==0 for v in violations[i].values()),
             full_write=not any(full[i].values()),
             unknown=unknown[i]==0 and all(v['unknown_complex_samples']==0 for v in stages.values()),
             tlast=len(events[i]['cp_last'])==len(events[i]['up_last'])==1,
             continuous=dac[i].interior_gap_cycles==0 and all(v['pass_regular'] for v in cadence.values()))
        if reservation:tests['reservation']=reservation['slots'][i]['pass']
        if guard:tests['starvation_guard_no_abort']=guard[i]['pass']
        first=stages['fir_output']['first_rf_cycle'];last=stages['fir_output']['last_rf_cycle']
        latency=dict(source_start_ps=(500+150000*i)*6400,
            first_output_ps=mod.RF_FIRST_PS+first*mod.RF_PS if first is not None else None,
            last_output_ps=mod.RF_FIRST_PS+last*mod.RF_PS if last is not None else None,
            first_output_delta_vs_original_S0_us=(first-old0['slots'][i]['stages']['fir_output']['first_rf_cycle'])*mod.RF_PS/1e6 if first is not None else None)
        if reservation:
            r=reservation['slots'][i]
            latency.update(last_grid_accept_ps=mod.RF_FIRST_PS+r['last_accept']*mod.RF_PS,
                           first_grid_release_ps=mod.RF_FIRST_PS+r['first_release']*mod.RF_PS,
                           last_grid_release_ps=mod.RF_FIRST_PS+r['last_release']*mod.RF_PS)
        rows.append(dict(slot=i,name=mod.NAMES[i],pass_all=all(tests.values()),tests=tests,stages=stages,
            numerical=checks[i],same_content_as_original_S0=fingerprints,cadence=cadence,
            fifo_read_empty={k:v.summary() for k,v in violations[i].items()},fifo_write_full=full[i],
            events=events[i],dac_wallclock=dac[i].summary(),udp=udp[i],latency=latency))
    expected_rows=(stop*mod.UDP_PS-mod.UDP_PS//2-mod.RF_FIRST_PS)//mod.RF_PS+1
    assert all(v==expected_rows for v in binding['row_counts'].values()),binding['row_counts']
    assert binding['ofdm_vs_rf_buffer_same_cycle'] and binding['upsampler_vs_rf_ofdm_same_cycle']
    assert not binding['rf_timestamp_formula_mismatches_first12']
    result=dict(name=name,path=str(path),analyzed_seconds=time.time()-begin,slots=rows,
        passing_slots=sum(r['pass_all'] for r in rows),total_slots=6,monitor_binding=binding,
        reservation=reservation,processing_ownership=ownership,starvation_guard=guard,stimulus=stim,trace_sha256={f:sha(path/f) for f in ('udp.csv','rf.csv','ofdm.csv','upsample.csv')},
        golden_analyzer=dict(path=str(E2/'analyze.py'),sha256=ANALYZER_PIN),
        original_reference_sha256=dict(S0=sha(E2/'analysis/S0.json'),S3=sha(E2/'analysis/S3.json')))
    if name=='original_S3':
        result['exact_reproduction_by_trace_sha']={f:result['trace_sha256'][f]==old3['trace_sha256'][f] for f in result['trace_sha256']}
        assert rows[5]['stages']['fir_input']['complex_samples']==40116
        assert rows[5]['stages']['fir_output']['complex_samples']==320928
        assert rows[5]['fifo_read_empty']['up_input']['events']==4586
        assert result['passing_slots']==5
    save(HERE/'analysis'/f'{name}.json',result)
    print(name,'PASS slots',result['passing_slots'],'/',6,flush=True)
    return name,result['passing_slots']


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--case',choices=['original_S3','S0','S1','S2','S3']);args=ap.parse_args()
    (HERE/'analysis').mkdir(exist_ok=True)
    if args.case:analyze(args.case);return
    with concurrent.futures.ProcessPoolExecutor(max_workers=5) as pool:
        summary=dict(pool.map(analyze,['original_S3','S0','S1','S2','S3']))
    save(HERE/'analysis/COUNTS.json',summary)
    assert summary==dict(original_S3=5,S0=6,S1=6,S2=6,S3=6),summary


if __name__=='__main__':main()
