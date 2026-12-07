"""Publication figures with content-addressed per-figure inventories."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from analyze import CLOCK, STEP, METHODS, K, TDM, db, digest, rd_stats, table

COLORS = {'DMRS':'#087e89','FULL':'#bb4938'}
DISPLAY={'DMRS':'DMRS (580 pilots)','FULL':'Full grid (all occupied REs)'}


def finish(fig, out, name, inputs, labels, note):
    # A single row per distinct contributing window, including both sides of any comparison.
    unique={(r['session'],r['burst'],r['w']):r for r in inputs}
    fields=('session','burst','w','seq','tick','tx_sha','raw_sha')
    rows=[{k:r[k] for k in fields} for r in unique.values()]
    manifest=out/(name+'_inputs.tsv')
    table(manifest, rows)
    stamp=digest(manifest)
    fig.text(.08,.079,labels,fontsize=8.8,color='#263443')
    fig.text(.08,.049,note,fontsize=8.4,color='#374753')
    fig.text(.08,.020,'Input-set SHA-256  '+stamp+'   •   '+manifest.name,fontsize=7.6,family='monospace')
    dest=out/(name+'.png')
    fig.savefig(dest,dpi=155,metadata={'Title':fig._suptitle.get_text(),'Description':labels+' | '+note+' | '+stamp})
    plt.close(fig)
    return dict(image=dest.name,sha256=digest(dest),inputs=manifest.name,inputs_sha256=stamp,
                windows=len(rows),selection=labels,notes=note)


def example(out,b):
    fig,ax=plt.subplots(2,2,figsize=(12.5,8.8))
    fig.subplots_adjust(left=.085,right=.92,top=.89,bottom=.17,hspace=.39,wspace=.26)
    fig.suptitle('One 64-window aperture on the conducted path',fontsize=19,x=.085,ha='left',fontweight='bold')
    anchor=int(np.mean(abs(b.profiles['DMRS'])**2,axis=0).argmax())
    for j,m in enumerate(METHODS):
        s,rp,volume,_=rd_stats(b.profiles[m])
        ax[0,0].plot(np.arange(K),db(rp),label=DISPLAY[m],color=COLORS[m],lw=.9,alpha=.83)
        freqs=np.fft.fftshift(np.fft.fftfreq(b.n,STEP/CLOCK))
        ax[0,1].plot(freqs,db(abs(volume[:,anchor])**2),color=COLORS[m],lw=1.35,label=DISPLAY[m])
        bins=(anchor+np.arange(-36,37))%K
        df=CLOCK/(b.n*STEP)
        im=ax[1,j].imshow(db(abs(volume[:,bins])**2),vmin=-85,vmax=0,cmap='magma',
            origin='lower',aspect='auto',interpolation='nearest',
            extent=(-36.5,36.5,freqs[0]-df/2,freqs[-1]+df/2))
        ax[1,j].set(title=DISPLAY[m]+'  ·  RD',xlabel=f'Range-bin offset from bin {anchor}',ylabel='Doppler (Hz)')
    ax[0,0].set(title='Range power integrated over Doppler',xlabel='Unshifted range bin',ylabel='dB re unit channel')
    ax[0,1].set(title=f'Doppler spectrum at the same tap (bin {anchor})',xlabel='Doppler (Hz)',ylabel='dB re unit channel')
    ax[0,0].legend(loc='upper right');ax[0,1].grid(alpha=.2)
    cax=fig.add_axes([.936,.182,.012,.28]);fig.colorbar(im,cax=cax,label='dB re unit channel')
    return finish(fig,out,'01_s5_aperture',b.refs,'P3PDUA BOOT01  /  p3_lab_20261207_P3PDUA_boot1/S5  /  w0–63 (seq 17–80)  /  CONDUCTED_STATIC | REPLAY',
                  'TX frame101 '+b.refs[0]['tx_sha']+'   ·   RX hashes in source table.')


def all_sense(out,bursts,measure):
    selected=[(key,b) for key,b in bursts.items() if b.role=='SENSE']
    fig,axes=plt.subplots(2,2,figsize=(12.8,8.5))
    fig.subplots_adjust(left=.09,right=.97,bottom=.18,top=.88,hspace=.43,wspace=.25)
    fig.suptitle('Paired improvement across all 34 sensing bursts',fontsize=19,x=.09,ha='left',fontweight='bold')
    metrics=[('range_floor_db','Range background reduction'),('pslr_db','Peak-to-sidelobe gain'),
             ('los_doppler_floor_db','Direct-tap Doppler floor reduction'),('off_range_doppler_floor_db','Off-range Doppler floor reduction')]
    for ax,(metric,title) in zip(axes.ravel(),metrics):
        ys=[]
        for key,b in selected:
            values={x['method']:x[metric] for x in measure if (x['session'],x['burst'])==key}
            ys.append((values['FULL']-values['DMRS'])*(1 if metric=='pslr_db' else -1))
        ax.axhline(0,color='#66747b',lw=.8)
        if metric!='pslr_db':ax.axhline(16.14,color='#996520',ls='--',lw=1,label='Independent-noise model, 16.14 dB')
        ax.scatter(np.arange(34),ys,c=(['#5c4e95']*2+['#007889']*2+['#bc503c']*30),s=25,zorder=3)
        ax.set(title=title,ylabel='Improvement (dB)',xticks=[0,1,2.6,5,13,23,33],
               xticklabels=['S4','S5','short','2','10','20','30'],xlabel='BOOT01 stage / BOOT04 short / long-session cycle')
        ax.tick_params(axis='x',labelsize=8,labelrotation=43)
        for x in (1.5,3.5):ax.axvline(x,color='#b8bdc2',lw=.8)
        ax.grid(axis='y',alpha=.22)
        if metric=='range_floor_db':ax.legend(loc='best',fontsize=8)
    rows=[r for _,b in selected for r in b.refs]
    return finish(fig,out,'02_sense_gain',rows,
        'BOOT01 S4 w0–15, S5 w0–63; BOOT04 tdm23_20261207_230634 / 230824, every SENSE w0–15 (2 + 30 bursts).',
        '592 measured RX windows | TX frame101 '+rows[0]['tx_sha']+' | Positive = improvement.')


def comm_plot(out,bursts,comparisons):
    selected=[(key,b) for key,b in bursts.items() if b.role=='COMM']
    fig,axes=plt.subplots(2,2,figsize=(12.8,8.7))
    fig.subplots_adjust(left=.09,right=.97,bottom=.19,top=.88,hspace=.38,wspace=.24)
    fig.suptitle('Communication windows versus the preceding SENSE w15',fontsize=18,x=.09,ha='left',fontweight='bold')
    metrics=[('peak_delta_bins','Range-peak shift (bins)'),('peak_strength_delta_db','Peak strength change (dB)'),
             ('common_phase_deg','Phase at the SENSE peak (degrees)'),('evm_pct','COMM full-grid EVM (%)')]
    for ax,(col,title) in zip(axes.ravel(),metrics):
        for m in METHODS:
            # EVM is a common diagnostic independent of the chosen ranging estimator.
            if col=='evm_pct' and m=='DMRS':continue
            for w in (0,1):
                rr=[r for r in comparisons if r['ref_kind']=='prev_last' and r['method']==m and r['w']==w]
                x=np.arange(32)+(-.16 if m=='DMRS' else .16)
                x=x+(-.05 if w==0 else .05)
                valid=np.array([r['common_usable'] if col=='common_phase_deg' else True for r in rr])
                y=np.array([r[col] for r in rr])
                marker='o' if w==0 else 'x'
                ax.scatter(x[valid],y[valid],marker=marker,c=COLORS[m],s=23,alpha=.8)
                if (~valid).any():
                    ax.scatter(x[~valid],y[~valid],marker=marker,c='#acb0b3',s=21)
        ax.axvline(1.5,color='#89949a',lw=1)
        ax.set(title=title,xlabel='2 short-session pairs, then 30 long-session pairs',xticks=[0,1,6,11,16,21,26,31],
               xticklabels=['1','2','5','10','15','20','25','30'])
        ax.grid(axis='y',alpha=.20)
    handles=[Line2D([],[],ls='',marker=m,color=COLORS[k],label=f'{k} w{w}') for k in METHODS for w,m in enumerate(('o','x'))]
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.976,.947),ncol=4,fontsize=8)
    refs=[]
    for (s,idx),b in selected:
        refs.extend([*b.refs,bursts[(s,idx-1)].refs[-1]])
    return finish(fig,out,'03_comm_vs_sense',refs,
        'BOOT04 tdm23_20261207_230634 + tdm23_20261207_230824. All COMM w0/w1 and immediately preceding SENSE w15.',
        'Teal = DMRS; rust = full grid; circle = w0; cross = w1. Gray phase points are >6 dB below the COMM peak at the reference bin.')


def slowtime(out,bursts,ts):
    name=TDM[1]
    rr=[r for r in ts if r['session']==name and r['method']=='FULL']
    fig,ax=plt.subplots(2,1,figsize=(12.5,7.9))
    fig.subplots_adjust(top=.88,bottom=.19,left=.09,right=.96,hspace=.39)
    fig.suptitle('The COMM sampling interval changes at burst boundaries',fontsize=18,x=.09,ha='left',fontweight='bold')
    xs=np.arange(1,len(rr)+1)
    ax[0].plot(xs[1:],[r['start_delta_s'] for r in rr[1:]],'o-',color='#ad4b37',ms=4,label='COMM start to next COMM start')
    ax[0].axhline(STEP/CLOCK,color='#087e89',ls='--',label='Inside each COMM pair: 0.504 ms')
    ax[0].set(xlabel='COMM burst within long session',ylabel='Seconds (log scale)',yscale='log',ylim=(.00025,4))
    ax[0].legend(loc='center right')
    for r in rr[1:]:
        ax[1].scatter(r['burst']//2,r['inter_fixed_deg'],color='#087e89' if r['inter_fixed_usable'] else '#b6b9bc',s=35)
    ax[1].axhspan(-20,20,color='#d9edeb');ax[1].set(ylim=(-185,185),yticks=[-180,-90,0,90,180],xlabel='COMM burst within long session',
       ylabel='Wrapped phase change (°)',title=f"Successive COMM w1 at one fixed SENSE-derived bin ({rr[0]['fixed_sense_bin']})")
    ax[1].grid(axis='y',alpha=.22)
    refs=[]
    for (s,_),b in bursts.items():
        if s==name:refs.extend(b.refs if b.role=='COMM' else b.refs[1:])
    return finish(fig,out,'04_comm_clock',refs,
        'BOOT04 tdm23_20261207_230824: COMM cycles 1–30 w0/w1; fixed bin selected from corresponding SENSE w1–15.',
        'Observed RF ticks, full-grid phases; gray = weak common tap. The within-pair interval is also the proposed contiguous B slot period.')


def comm_examples(out,bursts,comparisons):
    long = TDM[1]
    candidates = [r for r in comparisons if r['session']==long and r['method']=='FULL'
                  and r['w']==0 and r['ref_kind']=='prev_last']
    examples=[next(r for r in candidates if r['peak_delta_bins']==0),
              max(candidates,key=lambda r:abs(r['peak_delta_bins']))]
    fig,axes=plt.subplots(2,2,figsize=(12.2,8))
    fig.subplots_adjust(left=.09,right=.97,top=.85,bottom=.19,wspace=.21,hspace=.41)
    fig.suptitle('Communication and adjacent sensing range profiles',x=.09,ha='left',fontweight='bold',fontsize=18)
    refs=[]
    for col,example in enumerate(examples):
        number=example['burst']
        comm=bursts[(long,number)]
        sense=bursts[(long,number-1)]
        refs.extend([sense.refs[-1],*comm.refs])
        for row,method in enumerate(METHODS):
            ax=axes[row,col]
            ref=sense.profiles[method][-1]
            anchor=int(abs(ref).argmax())
            offset=np.arange(-12,13)
            bins=(anchor+offset)%K
            for profile,style,color,label in [(ref,'-','#243847','preceding SENSE w15'),
                    (comm.profiles[method][0],'-','#bb4938','COMM w0'),
                    (comm.profiles[method][1],'--','#087e89','COMM w1')]:
                ax.plot(offset,db(abs(profile[bins])**2),style,lw=1.6,color=color,label=label)
            ax.set(title=f'{method}   ·   COMM burst {number:02d}',xlabel=f'Range-bin offset from SENSE bin {anchor}',
                   ylabel='dB re unit channel',ylim=(-85,1))
            ax.grid(alpha=.2)
            if row==0 and col==0:ax.legend(loc='lower right',fontsize=8)
    ids=', '.join(str(r['burst']) for r in examples)
    return finish(fig,out,'05_comm_profiles',refs,
        f'BOOT04 {long}: COMM bursts {ids} w0/w1; preceding SENSE w15 in each case.',
        'Left: first same-peak pair. Right: first pair with the largest absolute peak shift. All comparisons are in COMM.tsv.')


def draw(out,bursts,sense,comm,ts):
    with plt.rc_context({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,
                         'axes.titlelocation':'left','axes.titlesize':12,'legend.frameon':False}):
        return [example(out,bursts[('BOOT01_S5',1)]),all_sense(out,bursts,sense),
                comm_plot(out,bursts,comm),slowtime(out,bursts,ts),comm_examples(out,bursts,comm)]
