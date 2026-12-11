# KresApp tanıtım videosu için özgün müzik (sıfırdan sentez; dış örnek/kayıt yok)
# kullanım: python3 muzik.py <çıktı.wav> <süre sn> <varyant 0-6>
import numpy as np, wave, sys
OUT=sys.argv[1]; DUR=float(sys.argv[2]); V=int(sys.argv[3]) if len(sys.argv)>3 else 0
SR=44100; BPM=[112,104,118,100,122,108,114][V%7]; B=60/BPM; TR=[0,2,-3,5,-2,3,-5][V%7]
N=int(SR*DUR); mix=np.zeros(N); rng=np.random.default_rng(7+V)
def f(m): return 440*2**((m+TR-69)/12)
def add(sig,t,gain=1.0):
    i=int(t*SR); j=min(N,i+len(sig))
    if i<N: mix[i:j]+=gain*sig[:j-i]
def tt(d): return np.arange(int(d*SR))/SR
def pluck(m,d=0.9):  # marimba benzeri
    t=tt(d); fr=f(m)
    s=np.sin(2*np.pi*fr*t)*np.exp(-t*5)+0.35*np.sin(2*np.pi*fr*4*t)*np.exp(-t*22)+0.15*np.sin(2*np.pi*fr*2*t)*np.exp(-t*9)
    a=np.minimum(1,t/0.004); return s*a
def bass(m,d):
    t=tt(d); fr=f(m)
    s=np.sin(2*np.pi*fr*t)+0.25*np.sin(2*np.pi*2*fr*t)
    env=np.minimum(1,t/0.01)*np.exp(-t*1.2)*np.minimum(1,(d-t)/0.05)
    return s*env
def pad(ms,d):
    t=tt(d); s=np.zeros_like(t)
    for m in ms:
        for det in (-0.12,0.12):
            fr=f(m)*2**(det/12)
            for h,a in ((1,1),(2,.18),(3,.08)):
                s+=a*np.sin(2*np.pi*fr*h*t+rng.uniform(0,6.28))
    env=np.minimum(1,t/0.35)*np.minimum(1,(d-t)/0.4)
    return s*env/len(ms)
def kick():
    t=tt(0.35); ph=2*np.pi*np.cumsum(50+90*np.exp(-t*30))/SR
    return np.sin(ph)*np.exp(-t*9)
def hat():
    t=tt(0.06); n=rng.standard_normal(len(t)); n=np.diff(n,prepend=0)
    return n*np.exp(-t*70)*0.5
def snap():
    t=tt(0.18); n=rng.standard_normal(len(t)); n=np.diff(n,prepend=0)
    return (n*np.exp(-t*28)*0.6+np.sin(2*np.pi*190*t)*np.exp(-t*30)*0.5)
# C – G – Am – F (Do majör), her akor bir ölçü
PR=[[([60,64,67],48),([59,62,67],43),([60,64,69],45),([60,65,69],41)],
    [([60,64,69],45),([60,65,69],41),([60,64,67],48),([59,62,67],43)],
    [([60,64,67],48),([60,65,69],41),([60,64,69],45),([59,62,67],43)],
    [([60,65,69],41),([60,64,67],48),([59,62,67],43),([60,64,69],45)]]
CH=PR[V%4]
ARP=[[0,1,2,4,2,1,3,2],[0,2,1,3,2,4,3,1],[4,2,1,0,1,2,3,2],[0,2,4,2,3,1,2,1]][(V//2)%4]  # akor tonları üzerinde 8'lik desen
bar=4*B; BARS=max(4,int((DUR-2.2)//bar))
for b in range(BARS):
    t0=b*bar; ch,root=CH[b%4]
    tones=[ch[0]+12,ch[1]+12,ch[2]+12,ch[0]+24,ch[1]+24]
    add(pad(ch,bar+0.3),t0,0.10)
    if b>=1:
        for k in range(4): add(bass(root,B*0.95),t0+k*B,0.30 if k%2==0 else 0.22)
    for k in range(8):
        m=tones[ARP[(k+b)%8] % len(tones)]
        if b==0 and k>=6: continue
        add(pluck(m),t0+k*B/2,0.16 if k%2==0 else 0.11)
    if b>=1 and b<BARS:
        for k in range(4):
            add(kick(),t0+k*B,0.38 if k in (0,2) else 0.0)
            if k in (1,3): add(snap(),t0+k*B,0.10)
        for k in range(8): add(hat(),t0+k*B/2+(0.02 if k%2 else 0),0.045 if k%2 else 0.028)
    if b in (3,7): # ölçü sonu küçük süsleme
        for i,m in enumerate([72,74,76,79]): add(pluck(m,0.6),t0+bar-B+i*B/4,0.10)
# kapanış: C akoru çalar ve söner
tend=BARS*bar
for i,m in enumerate([60,64,67,72,76]): add(pluck(m,2.0),tend+i*0.05,0.14)
add(pad([60,64,67],DUR-tend),tend,0.12); add(bass(48,DUR-tend),tend,0.3)
# basit yankı
for dly,g in ((0.137,0.22),(0.241,0.15),(0.373,0.09)):
    k=int(dly*SR); mix[k:]+=g*mix[:-k]
fade=np.ones(N); fl=int(1.2*SR); fade[-fl:]=np.linspace(1,0,fl); mix*=fade
mix/=np.max(np.abs(mix))*1.12
st=np.stack([mix,np.roll(mix,int(0.011*SR))*0.96],1)  # hafif stereo
with wave.open(OUT,'wb') as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((st*32767).astype('<i2').tobytes())
print('ok',len(mix)/SR)
