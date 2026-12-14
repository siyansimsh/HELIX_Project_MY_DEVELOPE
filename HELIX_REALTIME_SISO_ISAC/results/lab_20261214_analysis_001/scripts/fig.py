import pickle,numpy as np,matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt,glob
from matplotlib import font_manager as fm
import subprocess
fp=[l.split(':')[0] for l in subprocess.run(['fc-list'],capture_output=True,text=True).stdout.splitlines() if 'NotoSansCJK-Regular' in l or 'wqy' in l or 'uming' in l]
fp.sort(key=lambda p:'NotoSansCJK' not in p);fm.fontManager.addfont(fp[0]);F=fm.FontProperties(fname=fp[0]).get_name()
plt.rcParams.update({'font.family':[F,'DejaVu Sans'],'axes.unicode_minus':False})
ev=pickle.load(open('fspec2.pkl','rb'));W,CL=pickle.load(open('W.pkl','rb'))
allk={x[:3] for x in ev};print('not in W:',[k for k in allk if k not in W])
for k in allk-set(W):print(k,np.round([10*np.log10((abs(x[5])**2).mean()/x[6].mean()) for x in ev if x[:3]==k],1))
f=(np.arange(1740)-870)*.03
def avg(C):
    P=[(abs(np.array([a[1] for a in v]))**2).mean(0)/np.median(v[0][2]) for k,v in W.items() if CL[k]==C];m=np.mean(P,0)
    return 10*np.log10(np.convolve(np.pad(m,4,mode='edge'),np.ones(9)/9,'valid')),len(P)
v=W['fan_off_w64',20,1];p=(abs(v[0][1])**2)/np.median(v[0][2]);q=10*np.log10(np.convolve(p,np.ones(15)/15,'same'));i=np.flatnonzero(q[1000:]>12)+1000;print('b20 upper group edges MHz',f[i[0]],f[i[-1]])
ink,sec='#191919','#666666';fig,ax=plt.subplots(figsize=(12,6.2),dpi=140)
for C,col,lab in (('A','#257de0','802.11b 型（DSSS），{} 窗平均'),('B','#f47230','OFDM 型，{} 窗平均')):
    y,n=avg(C);ax.plot(f,y,color=col,lw=2,label=lab.format(n))
ax.axhline(0,color=sec,lw=1,ls=(0,(4,3)));ax.text(6.2,-.4,'乾淨窗的雜訊底（0 dB）',color=sec,ha='left',va='top',fontsize=10);ax.text(15.2,15.8,'4915.2 MHz＝10×fs/8\n固定雜散，乾淨窗也有，不是干擾',color=sec,ha='center',va='bottom',fontsize=10)
for x,t,dx,ha,y in ((-26.0,'2×2437＝4874.0 MHz\n二次諧波應在的位置（未檢出）',.35,'left',42.5),(-25.6,'ch6 鏡像 2 預測 4874.4 MHz\n（含取樣折疊；共軛複本，相干度 0.90）',.35,'left',37.3),(-5.4,'ch6 鏡像 1 預測\n2437＋2457.6＝4894.6 MHz',.4,'left',42.5)):
    ax.plot([x,x],[-3,y+1.2],color=ink,lw=1,ls='-' if x!=-26.0 else (0,(2,2)));ax.text(x+dx,y+1.2,t,color=ink,ha=ha,va='top',fontsize=10)
ax.set(xlim=(-26.6,26.4),ylim=(-3,45));ax.set_xlabel('相對 4.900 GHz 的頻率偏移（MHz）',color=sec);ax.set_ylabel('干擾功率／雜訊底（dB，每子載波）',color=sec)
t=ax.secondary_xaxis('top',functions=(lambda m:m/.03+870,lambda k:(k-870)*.03));t.set_xlabel('子載波 index k',color=sec);t.set_xticks([0,200,400,600,800,1000,1200,1400,1600]);
for a in (ax,t):
    a.tick_params(colors=sec,length=0)
    for s in a.spines.values():s.set_visible(False)
ax.grid(color='#e6e6e6',lw=.8);ax.set_axisbelow(True);ax.legend(frameon=False,loc='upper right',bbox_to_anchor=(1,.8),labelcolor=ink,fontsize=11)
fig.suptitle('干擾主要集中在 4894.6 MHz 附近，不在 k≈0',x=.065,ha='left',color=ink,fontsize=15);fig.tight_layout();fig.savefig('interference_spectrum.png',facecolor='white')
