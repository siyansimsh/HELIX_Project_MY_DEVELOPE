# drain command -> board replies / Host upload / RX IQ arrival times (ms) from a session pcap. Offline, read only. usage: drain_timing.py PCAP
import struct,sys
f=open(sys.argv[1],'rb');gh=f.read(24);mag=struct.unpack('<I',gh[:4])[0];ns=mag==0xa1b23c4d
pk=[]
while True:
    h=f.read(16)
    if len(h)<16:break
    s,u,cl,ol=struct.unpack('<IIII',h);d=f.read(cl);t=s+u*(1e-9 if ns else 1e-6)
    if len(d)<42 or d[12:14]!=b'\x08\x00' or d[23]!=17:continue
    ihl=(d[14]&15)*4;src=d[26:30];o=14+ihl;sp,dp,ln=struct.unpack('>HHH',d[o:o+6]);pl=d[o+8:]
    pk.append((t,src[3],sp,dp,ln-8,pl))
drains=[i for i,p in enumerate(pk) if p[1]==1 and p[3]==10000 and p[5].startswith(b'drain')]
print('drains',len(drains))
for k,i in enumerate(drains):
    t0=pk[i][0];end=drains[k+1] if k+1<len(drains) else len(pk)
    rep=[(round((p[0]-t0)*1e3,3),p[5][:4][::-1].hex()) for p in pk[i+1:end] if p[1]==128 and p[2]==10000][:3]
    up=[(p[0]-t0)*1e3 for p in pk[i+1:end] if p[1]==1 and p[3]==10001]
    rx=[(p[0]-t0)*1e3 for p in pk[i+1:end] if p[1]==128 and p[2]==10001]
    trig=[p for p in pk[max(0,i-6):i] if p[1]==1 and p[5].startswith(b'triggerTX')]
    print(k+1,pk[i][5].strip(),'trig',trig[-1][5].strip() if trig else None,'replies',rep,'upload n %d first %.3f last %.3f'%(len(up),up[0],up[-1]) if up else 'upload 0','rx grams',len(rx),('%.2f-%.2f'%(rx[0],rx[-1]) if rx else ''))
