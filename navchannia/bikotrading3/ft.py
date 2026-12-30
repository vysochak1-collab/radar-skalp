"""Події всіх стратегій + ознаки моменту входу + сітка виходів. Усе в бік угоди."""
import sys; sys.path[:0]=['/home/claude/scalp/ai/v7','/home/claude/scalp/ai/v6','/home/claude/scalp/ai/rr']
from n1 import *; import pandas as pd
A=pd.read_parquet('/home/claude/scalp/ai/v6/ev6.parquet'); A=A[~((A.s==3)&(A.tf==4))]; K=pd.read_parquet('/home/claude/scalp/ai/v6/evk.parquet'); K=K[(K.s==3)&(K.tf==4)&(K.p2>=1.5)]; B=pd.read_parquet('evn.parquet'); d=pd.concat([A,K,B]); d=d[(d.risk>.0007)&(d.risk<.5)]
d['id']=d.s*10+d.tf; rng=np.random.default_rng(0); d['u']=rng.random(len(d)); n=d.groupby('id').u.transform('size'); d=d[d.u<14000/n].sort_values(['coin','e']).reset_index(drop=True); print(len(d),d.groupby('id').size().to_dict())
D=np.load('/home/claude/scalp/ai/rr/d.npz'); S,G,F=D['S'],D['G'],D['F']; TM='BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT 1000PEPE SUI ENA ARB FET ZEC TAO NEAR WLD'.split()
SM=np.array([1,.5,.75,1.5,2.]); TK=np.array([1.,1.5,2,3,5,8,1e9]); BE=np.array([0.,1.,2.]); NS,NT,NB=len(SM),len(TK),len(BE)
@nb.njit(parallel=True,cache=True)
def grid(O,H,L,C,E,SD,RK,HD):
    n=len(E); out=np.full((n,NS,NT,NB),np.nan,np.float32); mf=np.zeros((n,3),np.float32); N=len(C)
    for q in nb.prange(n):
        e=E[q]; sd=SD[q]; p=C[e]; hold=min(HD[q],N-1-e)
        for a in range(NS):
            R=RK[q]*SM[a]; st0=p*(1-sd*R); alive=np.ones((NT,NB),nb.boolean); mx=0.; left=NT*NB
            for j in range(e+1,e+hold+1):
                lo=L[j] if sd>0 else H[j]; hi=H[j] if sd>0 else L[j]; m=sd*(hi/p-1)/R; w=sd*(lo/p-1)/R
                for b in range(NB):
                    be=BE[b]>0 and mx>=BE[b]; sl=(p if be else st0)
                    if sd*(lo-sl)<=0:
                        x=sd*((sl if sd*(O[j]-sl)>0 else O[j])/p-1)
                        for t in range(NT):
                            if alive[t,b]: out[q,a,t,b]=x; alive[t,b]=False; left-=1
                    else:
                        for t in range(NT):
                            if alive[t,b] and m>=TK[t]: out[q,a,t,b]=max(TK[t]*R,sd*(O[j]/p-1)); alive[t,b]=False; left-=1
                if a==0:
                    if alive[NT-1,0]: 
                        if m>mf[q,0]: mf[q,0]=m; mf[q,2]=j-e
                        if w<mf[q,1]: mf[q,1]=w
                if m>mx: mx=m
                if left==0: break
            if left>0:
                x=sd*(C[e+hold]/p-1)
                for t in range(NT):
                    for b in range(NB):
                        if alive[t,b]: out[q,a,t,b]=x
    return out,mf
def roll(x,n,f='mean'): r=pd.Series(x).rolling(n,min_periods=max(2,n//2)); return getattr(r,f)().values
HOLD={0:288,1:576,2:600,3:1200,4:4800}; res=[];mfs=[];fe=[]; btc,_=load('BTC'); bl=np.log(btc[:,3]); br=pd.Series(btc[:,3]).ewm(span=200*48).mean().values
BRE={}; z0=time.time(); LG={}
for k in T20: x=np.load(K5+k+'.npy') if 0 else load(k)[0][:,3]; LG[k]=np.log(x)
M=np.array([LG[k] for k in T20]); 
def br_(w): r=np.full_like(M,np.nan); r[:,w:]=M[:,w:]-M[:,:-w]; return np.nanmean(r>0,0),np.nanmean(r,0)
B4,_=br_(48); B24,_=br_(288)
for ci,k in enumerate(T20):
    g=d[d.coin==ci]; X,a=load(k); o,h,l,c,v,dl,oi=X.T; E=g.e.values.astype(np.int64); sd=g.sd.values.astype(float); r,mf=grid(o,h,l,c,E,sd,g.risk.values,np.array([HOLD[t] for t in g.tf.values],np.int64)); res.append(r); mfs.append(mf)
    lc=np.log(c); rv=roll(np.abs(np.diff(lc,prepend=lc[0])),288*3)*np.sqrt(288)+1e-9; f={}; lag=lambda x,w:x[E]-x[np.maximum(E-w,0)]
    f['vol']=rv[E]
    for w,nm in((3,'15хв'),(12,'1г'),(48,'4г'),(288,'1д'),(2016,'7д'),(8640,'30д')): f['рух '+nm]=sd*lag(lc,w)/(rv[E]*np.sqrt(w/288)); f['BTC '+nm]=sd*lag(bl,w)/(rv[E]*np.sqrt(w/288))
    lo_=pd.Series(np.log(np.where(oi>0,oi,np.nan))).values
    for w,nm in((12,'1г'),(48,'4г'),(288,'1д'),(2016,'7д')): f['OI '+nm]=lag(lo_,w)
    va=roll(v,2016)+1e-9
    for w,nm in((3,'15хв'),(12,'1г'),(48,'4г'),(288,'1д')): f['об\'єм '+nm]=np.log(roll(v,w)[E]/va[E]+1e-6); f['дельта '+nm]=sd*(roll(dl,w)/(roll(v,w)+1e-9))[E]
    f['EMA200 4г']=sd*np.log(c[E]/pd.Series(c).ewm(span=200*48).mean().values[E])/rv[E]; f['BTC EMA200']=sd*np.log(btc[E,3]/br[E])/rv[E]; f['EMA50 1г']=sd*np.log(c[E]/pd.Series(c).ewm(span=600).mean().values[E])/rv[E]
    for w,nm in((288,'доби'),(2016,'тижня'),(8640,'місяця')):
        H_=roll(h,w,'max')[E]; L_=roll(l,w,'min')[E]; p=(c[E]-L_)/(H_-L_+1e-12); f['місце в діапазоні '+nm]=np.where(sd>0,p,1-p)
    hv=roll(c*v,288); f['VWAP доби']=sd*np.log(c[E]/(roll((h+l+c)/3*v,288)/(roll(v,288)+1e-12))[E])/rv[E]
    f['ширина 4г']=np.where(sd>0,B4[E],1-B4[E]); f['ширина 1д']=np.where(sd>0,B24[E],1-B24[E])
    H1=np.minimum((E+1)//12-1,len(S)-1); s_=S[H1,ci]; f['оцінка ШІ']=sd*np.where(H1>=0,s_,np.nan); f['фандинг']=sd*np.nan_to_num(F[ci])[np.minimum(H1,F.shape[1]-1)]*1e4
    f['година']=((E+1)//12)%24; f['день']=((E+1)//288+4)%7; f['ризик %']=g.risk.values*100; f['ризик/vol']=g.risk.values/rv[E]; f['бік']=sd
    for z in 'p1 p2 p3 p4 p5 p6'.split(): f[z]=g[z].values
    fe.append(pd.DataFrame(f,index=g.index)); print(k,round(time.time()-z0),flush=True)
f=pd.concat(fe); f[['id','s','tf','coin','e','risk']]=d[['id','s','tf','coin','e','risk']]; f['mfe'],f['mae'],f['tm']=np.concatenate(mfs).T; f.to_parquet('ft.parquet'); np.save('grid.npy',np.concatenate(res)); print(f.shape)
