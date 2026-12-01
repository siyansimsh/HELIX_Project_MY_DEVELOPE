"""Offline DMRS range and sliding Doppler using P3P RF-window records."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import time

import numpy as np

from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders
from ..storage import PROJECT, REPO, atomic_json, checked, descriptor, load, sha256
from .range_doppler import CoherentSample, compute

HISTORY = REPO/'results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json'
TX_DERIVATION = PROJECT/'results/p3_replay_test_003/inputs/DERIVATION.json'
DMRS_SHA = 'b87654304337b935bda18018c5922f16de3939f9a5cfedc4166f6023b94a3602'
TX_101 = '1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2'
RX_101 = '9a68cc4ff5c632035de25aabfe704262c460070a0e29090fbd4459d2e9100d72'
NSC, SCS, HZ = 1740, 30000, 245760000
C = 299792458.


@dataclass
class Series:
    label: str
    samples: list
    inputs: dict
    warnings: list
    # Predeclared stationary phase reference; supplied by model or independent review.
    reference_bin: int | None = None


def pilots():
    product = load(HISTORY)['dmrs_cfr']['product']
    if product['sha256'] != DMRS_SHA:
        raise ValueError('DMRS coordinate source changed')
    mat = CanonicalReaders().mat(checked(product))
    k = mat['pilotSubcarrierZeroBased'].ravel().astype(int)
    symbols = mat['pilotSymbolZeroBased'].ravel()
    if not np.array_equal(k, np.sort(np.r_[0:NSC:6,1:NSC:6])) or not np.all(symbols == 2):
        raise ValueError('unexpected pilot allocation')
    return k, mat


def grid(path, scale):
    return CanonicalReaders().complex_samples(path,97440).reshape((NSC,14),order='F') / scale


def transmit_pilots(path,k,mat):
    x = grid(path,16384)[k,2]
    if not np.allclose(x,mat['pilotReference'].ravel(),rtol=0,atol=1/16384):
        raise ValueError('known TX grid DMRS mismatch')
    return x


def historical_tx():
    derived = load(TX_DERIVATION)
    checked(derived['source'])
    if derived['output']['sha256'] != TX_101:
        raise ValueError('11/12 TX identity changed')
    return checked(derived['output'],size=97440)


def nov12():
    k,mat = pilots()
    hist = load(HISTORY)
    rx = checked(hist['raw'],size=97440)
    if sha256(rx)!=RX_101:
        raise ValueError('11/12 RX identity changed')
    tx = historical_tx()
    x = transmit_pilots(tx,k,mat)
    y = grid(rx,1024)[k,2]
    ideal = y / mat['pilotReference'].ravel()
    golden = mat['pilotCfr'].ravel()
    if not np.allclose(ideal,golden,rtol=1e-12,atol=1e-12):
        raise ValueError('saved RX does not reproduce the archive DMRS export')
    sample = CoherentSample(y/x,k,hist['acquisition_id'],RX_101,0,None,None,None,None,'SAVED_RF_REPLAY')
    return Series('REPLAY',[sample],dict(tx=descriptor(tx),raw=hist['raw'],history=descriptor(HISTORY),
                  reference_cfr_max_error=float(np.max(np.abs(ideal-golden))),
                  quantized_tx_cfr_max_difference=float(np.max(np.abs(y/x-golden)))),
                  ['11/12 has one grid, no window RF tick or phase epoch'])


def synthetic(n, phase_jump=False, irregular=False):
    k,mat = pilots()
    tx = historical_tx()
    x = transmit_pilots(tx,k,mat)
    samples=[]
    for i in range(n):
        tick = (1<<32) + i*123776 + (8 if irregular and i==17 else 0)
        # Fixed zero-delay reference plus a delayed moving reflection. Inject into
        # quantized RX pilots, independently of the range/Doppler implementation.
        angle = 2*np.pi*(3/32)*(tick-(1<<32))/123776
        response = 2 + 0.75*np.exp(1j*(angle-2*np.pi*37*k/NSC))
        if phase_jump and i>=n//2:
            response *= 1j
        y=x*response
        iq=np.stack((np.rint(y.real*1024),np.rint(y.imag*1024)),axis=1).astype('<i2')
        y=(iq[:,0].astype(float)+1j*iq[:,1])/1024
        samples.append(CoherentSample(y/x,k,f'MODEL_{i}',hashlib.sha256(iq.tobytes()).hexdigest(),
                       i+1,tick,HZ,'MODEL_ADC','MODEL_STATIC_REFERENCE','SYNTHETIC'))
    return Series('SYNTHETIC',samples,dict(tx=descriptor(tx),model='quantized DMRS, stationary tap at zero',
                  target_delay_bin=37,target_doppler_hz=3*HZ/(32*123776)),[],0)


def from_session(root,review=None):
    cfg_path=root/'P3_SESSION_CONFIG.json'
    cfg=load(cfg_path)
    native_file=root/'p3_run/P3_SESSION_RECEIPT.json'
    native=load(native_file)
    n=cfg.get('replay_copies',0)
    if (not 2<=n<=256 or native['config_sha256']!=sha256(cfg_path) or native['mode']!=cfg['mode']
            or int(native['replay_copies'])!=n or len(cfg['input']['waveforms'])!=1):
        raise ValueError('wrong replay session identity')
    is_model=cfg['mode']=='OFFLINE_SHIM'
    if not is_model and cfg['mode']!='PHYSICAL_CONDUCTED':
        raise ValueError('unknown acquisition mode')
    label,kind=('SYNTHETIC','SYNTHETIC') if is_model else ('REPLAY','SAVED_RF_REPLAY')
    pins=dict(native=descriptor(native_file),config=descriptor(cfg_path),tx=cfg['input']['waveforms'][0])
    warnings=[]
    if (native['status']!='COMPLETE' or int(native['completed_grids'])!=n or
            int(native['stats'].get('done32_after',0))-int(native['stats'].get('done32_before',0))!=n):
        warnings.append('incomplete burst: '+native['status']+' '+native.get('first_error',''))
    k,mat=pilots()
    x=transmit_pilots(checked(pins['tx'],size=97440),k,mat)
    samples=[]
    oracle={}
    phase_epoch=None
    ref_bin=None
    if is_model:
        model_path=root/'P3_EMULATOR_RECEIPT.json'
        model=load(model_path)
        pins['model']=descriptor(model_path)
        oracle=model['synthetic_window_witness']
        if model['error'] or len(model['tx'])!=1 or model['tx'][0]['sha256']!=pins['tx']['sha256']:
            warnings.append('synthetic upload identity mismatch')
        if model.get('rx_source')=='identity':
            phase_epoch='MODEL_IDENTITY'
            ref_bin=0
    elif review is not None:
        # Reviewer binds independent event identity AND phase continuity; a
        # statement of ordered reception alone is insufficient.
        q=load(review)
        if (q.get('schema')!='P3P_WINDOW_PHASE_REVIEW_V1' or q.get('native_sha256')!=pins['native']['sha256']
                or q.get('tick_hz')!=HZ or q.get('sync_cfo_cpe_nco_reviewed') is not True
                or q.get('same_event_independently_verified') is not True or not q.get('phase_epoch')
                or type(q.get('stationary_reference_bin')) is not int or not 0<=q['stationary_reference_bin']<NSC):
            raise ValueError('invalid independent window/phase review')
        checked(q['evidence'])
        pins['review']=descriptor(review)
        rows=q['inputs']
        oracle={str(r['seq']):r for r in rows}
        if len(oracle)!=len(rows) or len(rows)!=n:
            raise ValueError('ambiguous review membership')
        phase_epoch=q['phase_epoch']
        ref_bin=q['stationary_reference_bin']
    else:
        warnings.append('untagged RX: independent window pairing and phase review absent')
    for i in range(n):
        path=root/'p3_run'/f'Grid_{i}.json'
        if not path.exists():
            warnings.append('missing RX/window record');break
        row=load(path)
        raw=checked(dict(row['raw'],size_bytes=int(row['raw']['size_bytes'])),root/'p3_run/engine/raw',size=97440)
        if (int(row['ordinal'])!=i or raw.name!=f'Packet_{i}.bin' or
                row['tx_waveform']['sha256']!=pins['tx']['sha256'] or row['capture']['complete']!='true'):
            raise ValueError('grid receipt binding')
        st=row['stamp']
        seq,tick=int(st['seq']),int(st['tick'])
        if int(st['lost']) or int(st['tick_hz'])!=HZ:
            warnings.append('stamp loss or clock mismatch')
        if is_model or review is not None:
            event=oracle.get(str(seq),{})
            if event.get('raw_sha256')!=row['raw']['sha256'] or event.get('tick')!=tick:
                warnings.append('independent event / raw mismatch')
        samples.append(CoherentSample(grid(raw,1024)[k,2]/x,k,f"{cfg['run_id']}_{i}",row['raw']['sha256'],
                                    seq,tick,HZ,'ADC_m2',phase_epoch,kind))
    return Series(label,samples,pins,sorted(set(warnings)),ref_bin)


def half_power_width(weights):
    """Full -3 dB mainlobe width, in original (unpadded) bins."""
    oversample=128
    spectrum=np.abs(np.fft.fft(weights,n=len(weights)*oversample))
    amplitude=spectrum/spectrum[0]
    threshold=2**-0.5
    index=int(np.flatnonzero(amplitude<threshold)[0])
    fraction=(amplitude[index-1]-threshold)/(amplitude[index-1]-amplitude[index])
    return 2*(index-1+fraction)/oversample


def analyze(series,out,window=32,hop=8,clutter=True):
    if not 16<=window<=128 or not 1<=hop<=window:
        raise ValueError('window 16..128, hop 1..window')
    start=time.perf_counter()
    out.mkdir(parents=True,exist_ok=False)
    rows=series.samples
    warnings=list(series.warnings)
    report=dict(label=series.label,inputs=series.inputs,grids=len(rows),warnings=warnings,window=window,
                hop=hop,static_clutter=clutter,rf_aperture_update_hz=None,rd_windows=0,
                range_bin_m=C/(2*NSC*SCS),delay_bin_s=1/(NSC*SCS),pilot_count=580,symbol_zero_based=2,
                range_axis='uncalibrated monostatic; Hann, sparse mask, grating sidelobes',
                range_nominal_bandwidth_hz=NSC*SCS,doppler_bin_hz=None)
    if rows:
        k=rows[0].subcarriers
        w=np.hanning(NSC)[k]
        mask=np.zeros(NSC)
        mask[k]=w
        report['range_psf_3db_width_m']=half_power_width(mask)*report['range_bin_m']
        report['pilot_comb_replica_290_bins_db']=float(20*np.log10(abs(np.fft.ifft(mask)[290])/np.mean(mask)))
        sparse=np.zeros((len(rows),NSC),complex)
        sparse[:,k]=np.array([r.cfr for r in rows])*w
        delay=np.fft.ifft(sparse,axis=1)*NSC/w.sum()
        np.savez_compressed(out/'range.npz',cfr=np.array([r.cfr for r in rows]),pilot_k=k,
            delay_complex=delay,range_m=np.arange(NSC)*report['range_bin_m'],
            sequence=np.array([r.sequence for r in rows]),ticks=np.array([0 if r.rf_ticks is None else r.rf_ticks for r in rows],dtype=np.uint64),
            tick_valid=np.array([r.rf_ticks is not None for r in rows]),label=series.label)
    if len(rows)<window:
        warnings.append(f'insufficient slow time: {len(rows)} grids for {window}-grid window')
    if series.reference_bin is None:
        warnings.append('no independently identified stationary phase reference')
    elif rows:
        ref=delay[:,series.reference_bin]
        strength=float(np.min(np.abs(ref)))
        drift=float(np.ptp(np.unwrap(np.angle(ref))))
        floor=float(np.median(abs(delay)))
        report['phase_check']=dict(stationary_bin=series.reference_bin,min_amplitude=strength,
                                   median_range_amplitude=floor,phase_span_rad=drift,
                                   max_phase_span_rad=0.35,required_reference_to_median=4)
        if strength<=max(1e-8,4*floor) or drift>0.35:
            warnings.append('stationary reference weak or phase discontinuous')
    if rows and all(r.rf_ticks is not None for r in rows):
        deltas=[b.rf_ticks-a.rf_ticks for a,b in zip(rows,rows[1:])]
        if any((b.sequence-a.sequence)%2**32!=1 for a,b in zip(rows,rows[1:])) or (deltas and
                (min(deltas)<=0 or min(deltas)!=max(deltas))):
            warnings.append('RF sequence gap or nonuniform tick interval')
    if not warnings:
        # Keep physical sequence in the receipt. Unwrap a valid uint32 rollover
        # into a monotonic sequence solely for the sliding FFT contract.
        from dataclasses import replace
        rows=[replace(r,sequence=rows[0].sequence+i) for i,r in enumerate(rows)]
        first=rows[0]
        q=dict(schema='HELIX_PHASE_QUALIFICATION_V1',qualified=True,source_kind=first.source_kind,
               clock_id=first.clock_id,phase_epoch=first.phase_epoch,rf_time_observed=True,
               sync_cfo_cpe_nco_reviewed=True,inputs=[dict(acquisition_id=r.acquisition_id,raw_sha256=r.raw_sha256) for r in rows])
        last=None
        for i in range(0,len(rows)-window+1,hop):
            result=compute(rows[i:i+window],q,clutter=clutter)
            if result['status']=='UNQUALIFIED':
                warnings.extend(result['reasons']);break
            last=np.array(result['power_db_relative'])
            axis=np.array(result['doppler_hz'])
            np.savez_compressed(out/f'rd_{i:04}.npz',label=series.label,db=last,doppler_hz=axis,
                                range_m=result['range_m_uncalibrated'],begin_seq=rows[i].sequence,end_seq=rows[i+window-1].sequence)
            report['rd_windows']+=1
            if i==0:
                dt=(rows[1].rf_ticks-rows[0].rf_ticks)/first.tick_hz
                report.update(doppler_bin_hz=result['doppler_bin_hz'],rf_aperture_update_hz=1/(dt*hop),
                              doppler_psf_3db_width_hz=half_power_width(np.hanning(window))*result['doppler_bin_hz'],
                              observation_aperture_s=result['observation_aperture_s'],unambiguous_doppler_half_width_hz=0.5/dt)
        if last is not None:
            ri,di=np.unravel_index(np.argmax(last),last.shape)
            report.update(last_peak_range_bin=int(ri),last_peak_hz=float(axis[di]),last_peak_db=float(last[ri,di]),
                          zero_delay_dc_db=float(last[0,window//2]))
            if np.all(last<=-299):
                report.update(last_peak_range_bin=None,last_peak_hz=None,last_peak_db=None,
                              interpretation='no residual peak above numerical floor')
            from matplotlib.figure import Figure
            fig=Figure(figsize=(8,4),layout='constrained')
            ax=fig.subplots()
            image=ax.pcolormesh(axis,np.arange(NSC)*report['range_bin_m'],last,shading='auto',cmap='viridis',
                                vmin=max(-150,float(last.max())-50),vmax=max(-100,float(last.max())))
            ax.set(xlabel='Doppler (Hz)',ylabel='Uncalibrated monostatic range (m)',title=series.label+' | last complete RF window')
            fig.colorbar(image,ax=ax,label='Relative amplitude (dB)')
            fig.savefig(out/'last_rd.png',dpi=140)
    report['status']='RD_AVAILABLE' if report['rd_windows'] and not warnings else 'DOPPLER_UNAVAILABLE'
    report['processing_wall_seconds']=time.perf_counter()-start
    report['offline_maps_per_wall_second']=report['rd_windows']/report['processing_wall_seconds'] if report['rd_windows'] else None
    report['display_refresh_hz']=None
    atomic_json(out/'RD.json',report)
    return report
