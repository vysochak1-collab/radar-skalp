from b4 import *; import gzip,struct,datetime as dt
C=lambda r,**k:{**dict(slots=4,stop=4,flip=0,ltot=99,lpos=99,risk=r,lnet=30*r,ddstart=.05,ddfull=.2),**k}
print('== остаточні правила'); 
for r in(.005,.01,.015,.02,.03):
    port.P=P; line(f'{100*r}% цілодобово',sim(**C(r))); port.P=Q; line(f'{100*r}% руками (сон 0–8, +15 хв)',sim(Sx=X,**C(r))); port.P=P
line('1% без гальма',sim(**C(.01,ddstart=1,ddfull=2))); line('1% без балансу LONG/SHORT',sim(**C(.01,lnet=99))); line('1% стоп 2σ',sim(**C(.01,stop=2))); line('1% тримати 4 год',sim(**C(.01,hold=4,flip=-99)))
line('1% глибокий ведмідь ×0.5',sim(rm=(1,1,1,1,.5),**C(.01)))
print('== перевірка на випадковість: монети переставлено'); rng=np.random.default_rng(1); a=[]
for t in range(30):
    pm=rng.permutation(20); Y=S[:,pm].astype('f8')*np.sign(rng.random(20)-.5); E=sim(Sx=Y,**C(.01))[0]; a.append(stat(E)[2])
print('Шарп із випадковими сигналами: середній',np.mean(a).round(2),'найкращий',np.max(a).round(2),'справжній',round(stat(sim(**C(.01))[0])[2],2))
for nm,PP,SX in(('цілодобово',P,None),('руками',Q,X)):
    port.P=PP; E,x,T,_=sim(Sx=SX,**C(.01)); w=T[:,3]>0; r=T[:,3]/T[:,7]; y=np.searchsorted([YH[k]-h0 for k in range(2024,2028)],np.arange(len(E)),'right')+2023; R=mon(E)[:,0]-1
    print(nm,'угод',len(T),'виграшних',w.mean().round(3),'виграш/програш',round(r[w].mean()/-r[~w].mean(),2),'PF',round(T[w,3].sum()/-T[~w,3].sum(),2),'на угоду',round(100*r.mean(),3),'% рахунку; роки',[f'{100*(E[y==k][-1]/E[y==k][0]-1):+.0f}%' for k in range(2023,2027)],'місяців у плюс',(R>0).sum(),'/',len(R),'гірший',round(100*R.min(),1),'медіана годин',np.median(T[:,5]),'причини',dict(zip(*np.unique(T[:,6],return_counts=True))))
port.P=P
# еталон для Kotlin: 40 днів на 5-хв свічках
a=YH[2025]+24*30; b=a+24*40; r=.02; k=C(r); E,x,T,_=sim(h0=a,h1=b,**k); 
with gzip.open('rakhunok.bin.gz','wb') as f:
    f.write(struct.pack('>iii',a,b-a,len(T))); f.write(np.asarray(P[:,a*12:b*12],'>f8').tobytes()); f.write(np.asarray(S[a:b],'>f8').tobytes()); f.write(np.asarray(G[a:b],'>f8').tobytes()); f.write(np.asarray(F[:,a:b],'>f8').tobytes()); f.write(np.asarray(FEE,'>f8').tobytes()); f.write(struct.pack('>d',TH[.95][a])); f.write(np.asarray(E,'>f8').tobytes()); f.write(np.asarray(T[:,[0,1,2,3,5,6]],'>f8').tobytes())
import os; print('еталон',len(T),'угод',E[-1],os.path.getsize('rakhunok.bin.gz'))
