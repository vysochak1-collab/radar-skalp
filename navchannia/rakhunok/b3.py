from port import *; import port
B=dict(slots=6,stop=4,flip=0,ltot=99,lpos=99,risk=.02,lnet=.6)
line('еталон: ризик 2%, нетто .6',sim(**B)); Z7=[2,3,11,12,13,14,15]
line('лише 7 монет',sim(coins=Z7,**B)); line('7 монет, топ 10%',sim(q=.9,coins=Z7,**B))
line('без монет із комісією',sim(coins=[i for i in range(20) if FEE[i]==0],**B))
for s in (3,4,5): line(f'позицій {s}',sim(**{**B,'slots':s}))
# втома й сон: входи та виходи за ШІ лише у вікні годин (Київ ≈ UTC+2/3); стоп на біржі діє завжди
import numba as nb
hr=np.arange(len(S)); 
def awake(a,b,off=2):   # момент відповіді T=h+1, київська година
    k=((hr+1+off)%24); return (k>=a)&(k<b) if a<b else (k>=a)|(k<b)
def masked(a,b): X=S.astype('f8').copy(); X[~awake(a,b)]=np.nan; return X
# виходи: поки спимо, позиція тримається; масковані значення NaN → вихід лише за часом у книзі
for a,b in((8,24),(9,23),(7,1),(17,24)): line(f'лише {a}:00–{b}:00',sim(Sx=masked(a,b),**B))
# затримка: ціна входу й виходу через d×5 хв
def delayed(d):
    Q=P.copy(); n=len(S)*12; j=np.arange(11,n-d,12); Q[:,j,3]=P[:,j+d,3]; return Q
P0=port.P
for d in(1,3,6): port.P=delayed(d); line(f'затримка {5*d} хв',sim(**B))
port.P=delayed(3); line('затримка 15 хв + сон 0–8',sim(Sx=masked(8,24),**B)); port.P=P0
for m in(1.5,2,3): old=port.SLIP; port.SLIP=old*m; line(f'прослизання ×{m}',sim(**B)); port.SLIP=old
# комісія найгірша
f=port.FEE.copy(); port.FEE=np.maximum(f*2,0); line('комісії ×2',sim(**B)); port.FEE=f
E,x,T,h0=sim(**B); y=np.searchsorted([YH[k]-h0 for k in range(2024,2028)],np.arange(len(E)),'right')+2023
for Y in range(2023,2027): e=E[y==Y]; print(Y,f'{100*(e[-1]/e[0]-1):+.0f}% просадка {100*(1-e/np.maximum.accumulate(e)).max():.0f}%, угод {(np.searchsorted([YH[k] for k in range(2024,2028)],T[:,0],"right")+2023==Y).sum()}')
mo=np.arange(0,len(E),730); r=np.diff(E[mo])/E[mo][:-1]; print('місяців у плюс',(r>0).sum(),'з',len(r),'гірший',f'{100*r.min():.0f}%','кращий',f'{100*r.max():.0f}%'); R=T[:,3]/T[:,4]; w=T[:,3]>0
print('виграшних',w.mean().round(3),'сер. виграш/програш',(T[w,3]/T[w,7]).mean()/-(T[~w,3]/T[~w,7]).mean(),'середня тривалість',T[:,5].mean(),'поспіль збиткових',max(len(s) for s in ''.join('L' if not a else 'W' for a in w).split('W')),'позицій водночас — плече макс',x.max())
