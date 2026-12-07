"""Compare same-burst and neighbouring physical observations; keep gaps on the RF clock."""
import numpy as np
from analyze import METHODS, TDM, K, CLOCK, STEP, db, power, delta, dist

# The common tap's angle is classified as usable only when BOTH measurements are within
# 6 dB of their individual maxima. Unfiltered measurements are retained in the TSV.
MIN_COMMON_DB = -6.


def phase(z):
    return float(np.angle(z, deg=True))


def comparison(a, b):
    """a is a COMM window, b its reference. Use b's peak as the common delay bin."""
    ia, ib = int(abs(a).argmax()), int(abs(b).argmax())
    ratio = a[ib]/b[ib]
    return dict(peak_bin=ia, ref_peak_bin=ib, peak_delta_bins=int(delta(ia,ib)),
                peak_db=float(db(power(a[ia]))), ref_peak_db=float(db(power(b[ib]))),
                peak_strength_delta_db=float(db(power(a[ia]/b[ib]))),
                phase_at_own_peaks_deg=phase(a[ia]/b[ib]),
                common_tap_db=float(db(power(a[ib]))), ref_tap_db=float(db(power(b[ib]))),
                common_delta_db=float(db(power(ratio))), common_phase_deg=phase(ratio),
                common_usable=bool(db(power(a[ib]/a[ia]))>=MIN_COMMON_DB),
                profile_similarity=float(abs(np.vdot(a,b))/(np.linalg.norm(a)*np.linalg.norm(b))))


def angle_stats(angles):
    values=np.asarray(angles,float)
    if not len(values):
        return dict(n=0)
    return dict(n=len(values), circular_resultant=float(abs(np.mean(np.exp(1j*np.deg2rad(values))))),
                abs_deg=dist(abs(values)), within20=int(np.sum(abs(values)<=20)))


def comparisons(bursts):
    rows, timing, summary = [], [], {}
    for name in TDM:
        pairs=[(key,b) for key,b in bursts.items() if key[0]==name and b.role=='COMM']
        senses=[b for (s,i),b in bursts.items() if s==name and b.role=='SENSE']
        # Choose a physically common delay bin from SENSE ONLY (steady windows, pooled power).
        # It stays fixed across all COMM bursts in this session, even if their range peaks move.
        anchors={m:int(np.mean([np.mean(power(b.profiles[m][1:]),axis=0) for b in senses],axis=0).argmax())
                 for m in METHODS}
        for j, ((s,number), b) in enumerate(pairs):
            prev=bursts[(s,number-1)]
            nex=bursts.get((s,number+1))
            assert prev.role=='SENSE' and (not nex or nex.role=='SENSE')
            time=b.refs[0]['tick']
            for m in METHODS:
                for w in (0,1):
                    # The physically closest windows before and after the burst; keep next w1
                    # separately to distinguish the following burst's first-window transient.
                    refs=[('prev_last',prev,prev.n-1)]
                    if nex:
                        refs.extend([('next_first',nex,0),('next_w1',nex,1)])
                    if w==0:
                        refs.append(('same_w1',b,1))
                    for kind,target,t in refs:
                        f, g=b.refs[w], target.refs[t]
                        rows.append(dict(session=s, burst=number, w=w, method=m, ref_kind=kind,
                            ref_burst=g['burst'], ref_w=t, seq=f['seq'], tick=f['tick'],
                            ref_seq=g['seq'], ref_tick=g['tick'], gap_s=(f['tick']-g['tick'])/CLOCK,
                            tx_sha=f['tx_sha'], raw_sha=f['raw_sha'], ref_tx_sha=g['tx_sha'],
                            ref_raw_sha=g['raw_sha'], evm_pct=b.evm[w], ref_evm_pct=target.evm[t],
                            **comparison(b.profiles[m][w],target.profiles[m][t])))
                tap=anchors[m]
                a=b.profiles[m][1]
                previous=pairs[j-1][1] if j else None
                dt=time-previous.refs[0]['tick'] if previous else None
                fixed_rel=float(db(power(a[tap])/np.max(power(a))))
                item=dict(session=s,burst=number,method=m,start_seq=b.refs[0]['seq'],start_tick=time,
                          w1_tick=b.refs[1]['tick'],within_ticks=b.refs[1]['tick']-time,evm_w0=b.evm[0],evm_w1=b.evm[1],
                          sense_to_comm_s=(time-prev.refs[-1]['tick'])/CLOCK, start_delta_ticks=dt,
                          start_delta_s=dt/CLOCK if previous else None,
                          nearest_lattice_residual_ticks=(dt+STEP//2)%STEP-STEP//2 if previous else None,
                          fixed_sense_bin=tap, fixed_response_phase_deg=phase(a[tap]),fixed_relative_db=fixed_rel,
                          intra_fixed_deg=phase(a[tap]/b.profiles[m][0,tap]), inter_fixed_deg=None,
                          inter_fixed_usable=None, inter_previous_peak_bin=None,
                          inter_previous_peak_deg=None,inter_previous_peak_usable=None)
                if previous:
                    old=previous.profiles[m][1]
                    item['inter_fixed_deg']=phase(a[tap]/old[tap])
                    item['inter_fixed_usable']=bool(fixed_rel>=MIN_COMMON_DB and db(power(old[tap])/np.max(power(old)))>=MIN_COMMON_DB)
                    c=comparison(a,old)
                    item.update(inter_previous_peak_bin=c['ref_peak_bin'],
                                inter_previous_peak_deg=c['common_phase_deg'],
                                inter_previous_peak_usable=c['common_usable'])
                timing.append(item)
        per_method={}
        for m in METHODS:
            method_rows=[r for r in rows if r['session']==name and r['method']==m]
            subset=[r for r in timing if r['session']==name and r['method']==m]
            tests={}
            for kind in ('same_w1','prev_last','next_first','next_w1'):
                for w in (0,1):
                    rr=[r for r in method_rows if r['ref_kind']==kind and r['w']==w]
                    if not rr:continue
                    usable=[r for r in rr if r['common_usable']]
                    tests[f'{kind}_w{w}']=dict(n=len(rr), usable=len(usable), delta_bin=dist([r['peak_delta_bins'] for r in rr]),
                        same_bin=sum(r['peak_delta_bins']==0 for r in rr), peak_db=dist([r['peak_strength_delta_db'] for r in rr]),
                        common_db=dist([r['common_delta_db'] for r in rr]), phase=angle_stats([r['common_phase_deg'] for r in usable]),
                        evm_pct=dist([r['evm_pct'] for r in rr]), similarity=dist([r['profile_similarity'] for r in rr]),
                        # Predeclared descriptive gate, not firmware or a qualification change.
                        stable=sum(r['common_usable'] and abs(r['peak_delta_bins'])<=1 and abs(r['common_delta_db'])<=3
                                   and abs(r['common_phase_deg'])<=20 for r in rr))
            transitions=[r for r in subset if r['inter_fixed_deg'] is not None]
            per_method[m]=dict(anchor_bin=anchors[m],comparisons=tests,
                inter_fixed_all=angle_stats([r['inter_fixed_deg'] for r in transitions]),
                inter_fixed_strong=angle_stats([r['inter_fixed_deg'] for r in transitions if r['inter_fixed_usable']]),
                inter_previous_peak_strong=angle_stats([r['inter_previous_peak_deg'] for r in transitions
                                                        if r['inter_previous_peak_usable']]),
                fixed_w1_strong=sum(r['fixed_relative_db']>=MIN_COMMON_DB for r in subset))
        rr=[r for r in timing if r['session']==name and r['method']=='FULL']
        gaps=[r['start_delta_s'] for r in rr if r['start_delta_s'] is not None]
        intervals=[r['start_delta_ticks'] for r in rr if r['start_delta_ticks'] is not None]
        summary[name]=dict(bursts=len(rr),per_method=per_method,start_gap_s=dist(gaps),
             inter_start_exact_slot=sum(dt%STEP==0 for dt in intervals),intervals=len(intervals),
             slot_equivalents=dist(np.array(intervals)/STEP), prev_sense_end_gap_s=dist([r['sense_to_comm_s'] for r in rr]),
             total_span_s=(rr[-1]['w1_tick']-rr[0]['start_tick'])/CLOCK,
             occupied_fraction=2*len(rr)*STEP/(rr[-1]['w1_tick']-rr[0]['start_tick']+STEP))
    return rows,timing,summary
