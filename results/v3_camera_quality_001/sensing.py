from pathlib import Path
W=Path(__file__).resolve().parent
exec((W/'models.py').read_text().split('tests={}; stats=[];',1)[0])
def std(l):return dict(zip(('min','median','max'),map(float,np.percentile(l,[0,50,100]))))
def measures(p):
    x=unpack(p,16384);d=x.ravel(order='F')[idx]
    m=abs(x)>0;K=1740;w=np.hanning(K);w/=w.sum()
    inv=np.divide(1,x,out=np.zeros_like(x),where=m)
    unweighted=np.sum((w/m.sum(axis=1))**2*np.sum(abs(inv)**2,axis=1))
    weighted=np.sum(w**2/np.sum(abs(x)**2,axis=1))
    return dict(unweighted_variance=float(unweighted),energy_weighted_variance=float(weighted),nonzero=int(m.sum()),data_power=float(np.mean(abs(d)**2)),all_power=float(np.mean(abs(x)**2)),max_abs_component=float(np.max([abs(x.real),abs(x.imag)])),min_data_power=float(np.min(abs(d)**2)),max_data_power=float(np.max(abs(d)**2)),tx_clipped=int(np.sum(abs(x.real)>=32767/16384)+np.sum(abs(x.imag)>=32767/16384)))
q=[measures(c['tx']) for c in C[1::2]];m=[measures(W/'wave16'/f'Waveform_{i}.bin') for i in range(128)]
out={'Q32':{k:std([a[k] for a in q]) for k in q[0]},'M128':{k:std([a[k] for a in m]) for k in m[0]}}
db=lambda x:10*np.log10(x)
out['16_relative_to_Q_db']={k:std([db(a[k]/q[i%32][k]) for i,a in enumerate(m)]) for k in ('unweighted_variance','energy_weighted_variance','all_power','data_power')}
out['16_benefit_energy_weighted_vs_equal_division_db']=std([db(a['unweighted_variance']/a['energy_weighted_variance']) for a in m])
g=np.sqrt(5)/3; ideal=g*np.array([1,3])/np.sqrt(10); actual=np.round(16384*ideal)/16384
out['data_constellation']={'tx_gain':g,'component_levels_q':list(np.rint(16384*ideal).astype(int).tolist()),'quantization_rms_evm_percent':100*float(np.sqrt(np.sum(abs(actual-ideal)**2)/np.sum(abs(ideal)**2))),'ideal_avg_power_ratio_db':float(db(g*g)),'mean_inverse_normalized_symbol_energy':17/9,'equal_division_data_only_penalty_db_at_grid_gain':float(db((17/9)/(g*g)))}
(W/'sensing.json').write_text(json.dumps(out,indent=2))
print(out['16_relative_to_Q_db'],out['16_benefit_energy_weighted_vs_equal_division_db'],out['data_constellation'])
