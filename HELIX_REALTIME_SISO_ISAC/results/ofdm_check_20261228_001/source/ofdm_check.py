import sys, numpy as np
f, out = sys.argv[1], sys.argv[2]
FS, N = 61.44e6, 2048                       # 30 kHz spacing -> 2048 samples
w = np.fromfile(f, '<i2').reshape(-1, 4) / 32768.0       # I0 I1 Q0 Q1
x = np.empty(2 * len(w), complex); x[0::2] = w[:, 0] + 1j*w[:, 2]; x[1::2] = w[:, 1] + 1j*w[:, 3]
P = np.mean(abs(x)**2)
print(f'samples {len(x)}  length {len(x)/FS*1e6:.3f} us')
# 1. autocorrelation: OFDM repeats its tail as the cyclic prefix, N samples apart
lag = np.arange(200, 4001)
rho = np.array([abs(np.vdot(x[:-L], x[L:])) / (P*(len(x)-L)) for L in lag])
b = lag[rho.argmax()]; rest = rho[abs(lag-b) > 20]
print(f'1) peak at lag {b} = {b/FS*1e6:.2f} us -> spacing {FS/b/1e3:.2f} kHz; peak {rho.max():.4f}, elsewhere max {rest.max():.4f}')
# 2. where the prefixes are: one peak per OFDM symbol
c = x[:-N].conj() * x[N:]
m = abs(np.convolve(c, np.ones(144), 'valid')) / (144*P)
q = m.copy(); pk = []
while len(pk) < 20 and q.max() > 0.5: i = int(q.argmax()); pk.append(i); q[max(0, i-1000):i+1000] = 0
pk = sorted(pk); print(f'2) {len(pk)} prefixes found, spacing {np.diff(pk).tolist()}')
# 3. FFT each symbol, find phase blindly (4th power), no transmitted data used
pts = []
for i in pk:
    s = x[i+130:i+130+N]
    if len(s) < N: continue
    Y = np.fft.fftshift(np.fft.fft(s))[N//2-870:N//2+870]
    Z = (Y/abs(Y))**4; k = np.arange(1740)
    F = abs(np.fft.fft(Z, 65536)); d = np.fft.fftfreq(65536)[F.argmax()]
    Z = Z*np.exp(-2j*np.pi*d*k); S = np.convolve(np.pad(Z, 30, 'edge'), np.ones(61), 'valid')
    ph = (np.unwrap(np.angle(S)) + 2*np.pi*d*k)/4 - np.pi/4
    A = np.sqrt(np.convolve(np.pad(abs(Y)**2, 30, 'edge'), np.ones(61)/61, 'valid'))
    pts.append(Y*np.exp(-1j*ph)/A)
if pts:
    r = np.concatenate(pts); ideal = (np.sign(r.real)+1j*np.sign(r.imag))/np.sqrt(2)
    print(f'3) {len(pts)} symbols x 1740 subcarriers, blind QPSK error (EVM) {100*np.sqrt(np.mean(abs(r-ideal)**2)):.1f} %')
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
except ImportError: sys.exit('no matplotlib: numbers only')
plt.rcParams['font.size'] = 13; fig, a = plt.subplots(2, 2, figsize=(14, 9.5))
S = np.array([np.fft.fftshift(abs(np.fft.fft(x[j:j+1024]*np.hanning(1024)))**2) for j in range(0, len(x)-1024, 512)]).mean(0)
a[0,0].plot((np.arange(1024)-512)*FS/1024/1e6, 10*np.log10(S/np.median(S))); a[0,0].axvspan(-26.1, 26.1, color='orange', alpha=.2, label='1740 x 30 kHz = 52.2 MHz')
a[0,0].set(title='Received spectrum', xlabel='Offset from carrier (MHz)', ylabel='dB'); a[0,0].legend()
a[0,1].plot(lag/FS*1e6, rho); a[0,1].axvline(N/FS*1e6, color='r', ls='--', label='1 / 30 kHz = 33.33 us'); a[0,1].set(title='Autocorrelation: cyclic prefix', xlabel='Lag (us)', ylabel='Normalized'); a[0,1].legend()
a[1,0].plot(np.arange(len(m))/FS*1e6, m); a[1,0].set(title=f'One peak per OFDM symbol ({len(pk)} found)', xlabel='Time (us)', ylabel='Prefix match')
if pts: a[1,1].plot(r.real, r.imag, '.', ms=1.2, alpha=.3)
a[1,1].set(title='After FFT, no known data used', xlabel='I', ylabel='Q', xlim=(-2, 2), ylim=(-2, 2), aspect='equal')
fig.tight_layout(); fig.savefig(out, dpi=130); print('saved', out)
