from b5 import C,Q,X; from port import *; import port,gzip,struct,os
C0=lambda r,**k:C(r,**{'ddstart':1,'ddfull':2,**k}); hr=np.arange(len(S)); kh=(hr+3)%24
print('#== ніч: сон 0–8, +15 хв, ризик 1%'); port.P=Q
line('# звичайно',sim(Sx=X,**C0(.01)))
for b in(1,2,3,4,6):
    Y=X.copy(); m=kh>=24-b; Z_=Y[m]; T_=np.repeat(TH[.95][:len(S),None],20,1)[m]; Z_=np.where(np.abs(Z_)>=T_,np.sign(Z_)*T_*.999,Z_); Y[m]=Z_; line(f'# не входити останні {b} год перед сном',sim(Sx=Y,**C0(.01)))
Y=X.copy(); Y[kh==23]=np.nan_to_num(Y[kh==23]); 
for f in(1,2,4): 
    # перед сном закрити ті, де впевненість нижча за f: реалізовано зсувом оцінки о 23:00 (годину без входів)
    line(f'# вихід при {f} завжди',sim(Sx=X,**C0(.01,flip=f)))
for st in(2,3,5,6): line(f'# стоп {st}σ',sim(Sx=X,**C0(.01,stop=st)))
for a,b in((22,6),(23,7),(1,9),(2,10)):
    U=S.astype('f8').copy(); s=(kh>=a)|(kh<b) if a>b else (kh>=a)&(kh<b); U[s]=np.nan; line(f'# сон {a}–{b}',sim(Sx=U,**C0(.01)))
port.P=P
print('#== контроль: зсув сигналів у часі та переставлені монети'); rng=np.random.default_rng(1); a=[];b=[]
for t in range(40):
    sh=int(rng.integers(500,30000)); w=S[YH[2023]:len(S)-2].astype('f8'); Y=np.full(S.shape,np.nan); Y[YH[2023]:len(S)-2]=np.roll(w,sh,0); Y[np.isnan(G)]=np.nan; a.append(stat(sim(Sx=Y,**C0(.01))[0])[2])
    Y=S[:,rng.permutation(20)].astype('f8'); Y[np.isnan(G)|np.isnan(S)]=np.nan; b.append(stat(sim(Sx=Y,**C0(.01))[0])[2])
print('# зсув у часі: середній Шарп',np.mean(a).round(2),'найкращий',np.max(a).round(2),'| чужі монети: середній',np.mean(b).round(2),'найкращий',np.max(b).round(2),'| справжній',round(stat(sim(**C0(.01))[0])[2],2))
for nm,PP,SX in(('цілодобово',P,None),('руками',Q,X)):
    for r_ in(.005,.01,.015,.02,.03):
        port.P=PP; E,x,T,h0=sim(Sx=SX,**C0(r_)); y=np.searchsorted([YH[k]-h0 for k in range(2024,2028)],np.arange(len(E)),'right')+2023; w=T[:,3]>0; line(f'# {nm} {100*r_}%',(E,x,T,h0)); 
        if r_==.01: print('#   роки',[f'{100*(E[y==k][-1]/E[y==k][0]-1):+.0f}%' for k in range(2023,2027)],'угод',len(T),'виграшних',w.mean().round(3),'PF',round(T[w,3].sum()/-T[~w,3].sum(),2),'години мед.',np.median(T[:,5]),'макс.',T[:,5].max())
port.P=P; a=YH[2025]+24*30; b=a+24*40; E,x,T,_=sim(h0=a,h1=b,**C0(.02))
with gzip.open('rakhunok.bin.gz','wb') as f:
    f.write(struct.pack('>iii',a,b-a,len(T))); f.write(np.asarray(P[:,a*12:b*12],'>f8').tobytes()); f.write(np.asarray(S[a:b],'>f8').tobytes()); f.write(np.asarray(G[a:b],'>f8').tobytes()); f.write(np.asarray(F[:,a:b],'>f8').tobytes()); f.write(np.asarray(FEE,'>f8').tobytes()); f.write(struct.pack('>d',TH[.95][a])); f.write(np.asarray(E,'>f8').tobytes()); f.write(np.asarray(T[:,[0,1,2,3,5,6]],'>f8').tobytes())
print('# еталон',len(T),E[-1],os.path.getsize('rakhunok.bin.gz'))
