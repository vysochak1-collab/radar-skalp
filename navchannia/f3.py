import sys; sys.path.insert(0,'/home/claude/scalp/ai/v2'); sys.path.insert(0,'/home/claude/scalp/ai')
from feat import agg,zs,dif,IS,IU,D; from data import chans
import numpy as np,pandas as pd,json,warnings; warnings.simplefilter('ignore')
T20='BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT 1000PEPE SUI ENA ARB FET ZEC TAO NEAR WLD'.split(); G16=1451606400; OFF=(1609459200-G16)//3600; N16=(1798243200-G16)//3600; V3='/home/claude/scalp/ai/v3/'; NM=N16-OFF
BF={'BTC':'BTC','ETH':'ETH','LTC':'LTC','ETC':'ETC','XMR':'XMR','ZEC':'ZEC','DASH':'DSH','XRP':'XRP','IOTA':'IOT','EOS':'EOS','NEO':'NEO','OMG':'OMG','QTUM':'QTM'}
HR=(1,4,12,24,72,168,336)
def fillp(X,lim=24):
    X=X.astype('f8').copy(); f=pd.Series(X[:,3]).ffill(limit=lim).values; m=np.isnan(X[:,3]); X[m,:4]=f[m][:,None]; X[m&np.isfinite(f),4]=0; return X
def arch(sym):
    Z=np.load(V3+f'a/{sym}.npz'); P,S,F=Z['P'].astype('f8'),Z['S'].astype('f8'),Z['F'].astype('f8'); c=sym[:-4]; mul=1.
    if c.startswith('1000000'): mul=1e6;c=c[7:]
    elif c.startswith('1000'): mul=1e3;c=c[4:]
    elif c.startswith('1M'): mul=1e6;c=c[2:]
    B=P[:,:5].copy(); q=np.isfinite(P[:,3]); a=np.flatnonzero(q)[0] if q.any() else N16
    S2=S[:,:5].copy(); S2[:,:4]*=mul; B[:a]=S2[:a]
    if c in BF:
        b=np.load(V3+f'bfx_{BF[c]}.npy').astype('f8')[:,:5]; k=np.flatnonzero(np.isfinite(B[:,3])); e=k[0] if len(k) else N16; B[:e]=b[:e]
    # монети, що змінили номінал або «воскресли» після паузи: беремо лише після останнього довгого розриву
    k=np.flatnonzero(np.isfinite(B[:,3])); g=np.flatnonzero(np.diff(k)>24*14); 
    if len(g): B[:k[g[-1]]+1]=np.nan
    return dict(P=fillp(B),spot=S,mark=np.full(N16,np.nan),idx=np.full(N16,np.nan),fund=F,met=None)
def mexc(c):
    X=np.load(D+f'mx_{c}.npy')[:NM]; Z=np.load(V3+f'a/{c}USDT.npz'); o5=np.load(f'/home/claude/scalp/k5/oi_{c}.npy'); n5=len(o5)//12; O=pd.DataFrame(np.where(o5>0,np.log(np.where(o5>0,o5,1)),np.nan)); E=np.arange(n5)*12+11; M=O.ffill(limit=24).values[E][:,:4]; tk=np.log(np.clip(np.exp(O[4]),.05,20)).rolling(12,min_periods=4).mean().values[E]; met=np.full((NM,5),np.nan); met[:n5]=np.c_[M,tk]
    return dict(P=fillp(X[:,:5],6),spot=Z['S'][OFF:].astype('f8'),mark=X[:,3],idx=np.load(D+f'idx_{c}.npy')[:NM],fund=Z['F'][OFF:].astype('f8'),met=met)
class Mk:
    def __init__(s,data,h0):        # data: 20 монет ринку
        n=len(data['BTC']['P']); s.n=n; s.h0=h0; R={h:[] for h in HR}
        for c in T20:
            lc=np.log(data[c]['P'][:,3]); r=np.diff(lc,prepend=np.nan); sg=np.sqrt(pd.Series(r**2).ewm(span=400,min_periods=200).mean().values); sh=np.r_[np.nan,sg[:-1]]
            for h in HR: R[h].append(dif(lc,h)/(sh*np.sqrt(h)))
            if c=='BTC': s.rb=r; s.shb=sh
        s.b={h:R[h][0] for h in HR}; s.e={h:R[h][1] for h in HR}; s.m={h:np.nanmean(np.stack(R[h]),0) for h in HR}
        dv=np.full(n,np.nan); fg=np.full(n,np.nan); q=OFF+h0; a=np.load(D+'dvol_BTC.npy'); 
        for i0,src,dst in((0,a,dv),(0,np.load(V3+'fng16.npy'),fg)):
            if src is a: j=np.arange(n)+h0; k=(j>=0)&(j<len(a)); dst[k]=a[j[k]]
            else: j=np.arange(n)+q; k=j<len(src); dst[k]=src[j[k]]
        s.dv=pd.Series(dv).ffill(limit=6).values; s.fg=(fg-50)/25
def feats(W,mk,btc=False):
    V=W['P']; n=mk.n; lc=np.log(V[:,3]); r=np.diff(lc,prepend=np.nan); r2=pd.Series(r**2); sg=np.sqrt(r2.ewm(span=400,min_periods=200).mean().values); sh=np.r_[np.nan,sg[:-1]]; R={h:dif(lc,h)/(sh*np.sqrt(h)) for h in HR}
    T=mk.h0+np.arange(n)+1; hr=T%24; dw=((T//24)+4)%7; A=[];B=[];s=[];u=[]
    for q in(1,4,24): S,U=agg(V[:,:5],q); A.append(S);B.append(U)
    A[2][:,13]=0
    s+=[R[h] for h in HR]
    for h in(1,4,24,72): s+=[mk.b[h],mk.e[h],mk.m[h]]
    for h in(4,24,72,168): s.append(R[h]-mk.m[h])
    u+=[np.log(mk.shb)+5,np.log(sh)+5,np.log(np.sqrt(r2.rolling(24).mean().values)/sh),np.ones(n) if btc else pd.Series(r).rolling(168,min_periods=100).corr(pd.Series(mk.rb)).values,np.sin(hr*np.pi/12),np.cos(hr*np.pi/12),np.sin(dw*2*np.pi/7),np.cos(dw*2*np.pi/7)]
    Q=W['spot']; sv=pd.Series(Q[:,4]); sd=pd.Series(2*Q[:,5]-Q[:,4]); pv=pd.Series(V[:,4])
    for h in(1,4,24): s.append(5*(sd.rolling(h).sum()/(sv.rolling(h).sum()+1e-9)).values)
    u+=[np.log(sv.rolling(4).sum()/(4*sv.ewm(span=400,min_periods=200).mean().shift(1))+1e-2).values,zs(np.log((sv.rolling(24).sum()+1)/(pv.rolling(24).sum()+1)).values,400,200)]
    pr=pd.Series(np.clip((W['mark']/W['idx']-1)*1e4,-60,60)); m24=pr.rolling(24,min_periods=12).mean(); s+=[pr.values/10,m24.values/10,(pr-m24).values/10]
    fr=pd.Series(W['fund']); fd_=fr.dropna(); fr3=fd_.rolling(9,min_periods=3).mean().reindex(range(n)).ffill(limit=24).values; fr=fr.ffill(limit=24).values; s+=[np.clip(fr-1,-15,15)/3,np.clip(fr3-1,-15,15)/3]
    M=W['met'] if W['met'] is not None else np.full((n,5),np.nan); oi=M[:,0]; so=np.sqrt(pd.Series(dif(oi,1)**2).ewm(span=400,min_periods=100).mean()).shift(1).values; uo=[]
    for h in(1,4,24,72): x=np.clip(dif(oi,h)/(so*np.sqrt(h)),-6,6); uo.append(x); s.append(x*np.clip(R[h],-2,2))
    for j in(1,2,3): x=M[:,j]; s+=[zs(x,400,200) if np.isfinite(x).any() else x,dif(x,4)*10,dif(x,24)*5]
    s+=[M[:,4]*3,pd.Series(M[:,4]).rolling(4,min_periods=2).mean().values*5]; u+=uo+[np.log(mk.dv)-4,dif(np.log(mk.dv),24)*10]; s+=[mk.fg,dif(mk.fg,168)]
    S=np.nan_to_num(np.clip(np.concatenate(A+[np.stack(s,1)],1),-8,8)).astype('f2'); U=np.nan_to_num(np.clip(np.concatenate(B+[np.stack(u,1)],1),-8,8)).astype('f2'); assert S.shape[1]==150 and U.shape[1]==40
    y=np.stack([np.r_[lc[h:]-lc[:-h],np.full(h,np.nan)] for h in(1,4,12,24)],1)*1e4; return S,U,y.astype('f4'),(sg*1e4).astype('f4')
def seq(P,Pb):
    F=np.zeros((len(P),6),'f2')
    def b4(X,of): Y=X[of:]; m=len(Y)//4; Y=Y[:m*4].reshape(m,4,-1); v=Y[:,:,4].sum(1); return np.c_[Y[:,0,0],Y[:,:,1].max(1),Y[:,:,2].min(1),Y[:,-1,3],v,v/2],np.isfinite(Y[:,:,3]).all(1),of+np.arange(m)*4+3
    for of in range(4): bb,_,e=b4(Pb,of); B,ok,e=b4(P,of); f,_,_=chans(B,ok,bb); F[e]=np.nan_to_num(f[:,[0,1,2,3,4,6]])
    return F
if __name__=='__main__':
    import os,requests
    if not os.path.exists(V3+'fng16.npy'):
        X=np.full(N16,np.nan)
        for q in requests.get('https://api.alternative.me/fng/?limit=0',timeout=30).json()['data']: j=(int(q['timestamp'])-G16)//3600; X[max(j,0):max(j+24,0)]=float(q['value'])
        np.save(V3+'fng16.npy',X)
    C=json.load(open(V3+'coins200.json')); C=[c for c in C if os.path.exists(V3+f'a/{c}.npz')]
    M={c:mexc(c) for c in T20}; mk=Mk(M,0); out=[]
    def rowsok(y,s,P,mina=1600): ok=np.isfinite(y).all(1)&np.isfinite(s)&(s>5); k=np.flatnonzero(np.isfinite(P[:,3])); a=k[0] if len(k) else 0; ok[:a+mina]=0; return ok
    Z=[[] for _ in range(6)]; F=[]
    for i,c in enumerate(T20):
        S,U,y,s=feats(M[c],mk,c=='BTC'); ok=np.flatnonzero(rowsok(y,s,M[c]['P'])); [a.append(x) for a,x in zip(Z,(S[ok],U[ok],y[ok],s[ok],np.full(len(ok),i,'i2'),ok.astype('i4')))]; F.append(seq(M[c]['P'],M['BTC']['P']))
    np.savez(V3+'m20.npz',**{k:np.concatenate(v) for k,v in zip(('S','U','y','s','c','h'),Z)},F=np.stack(F)); print('MEXC 20:',sum(map(len,Z[5])),flush=True); del Z,F
    X={c:arch(c+'USDT') for c in T20}; mk=Mk(X,-OFF); Z=[[] for _ in range(6)]; F=[]; Pb=X['BTC']['P']; use=[]
    for i,c in enumerate(C):
        W=X.get(c[:-4]) or arch(c)
        if np.isfinite(W['P'][:,3]).sum()<3000: continue
        S,U,y,s=feats(W,mk,c=='BTCUSDT'); P=W['P']; ok=rowsok(y,s,P); dead=pd.Series((np.diff(P[:,3],prepend=np.nan)==0).astype(float)).rolling(48).mean().values>.6; ok&=~dead; ok&=(np.arange(N16)+i)%4==0; ok=np.flatnonzero(ok); k=len(use); use.append(c); [a.append(x) for a,x in zip(Z,(S[ok],U[ok],y[ok],s[ok],np.full(len(ok),k,'i2'),(ok-OFF).astype('i4')))]; F.append(seq(P,Pb))
        if i%40==0: print(i,c,len(ok),flush=True)
    R={k:np.concatenate(v) for k,v in zip(('S','U','y','s','c','h'),Z)}
    for k,v in R.items(): np.save(V3+f'z_{k}.npy',v)
    np.save(V3+'z_F.npy',np.stack(F)); json.dump(use,open(V3+'use.json','w')); print('архів:',len(use),'монет',R['S'].shape,'до 2021:',int((R['h']<0).sum()),'до 2018:',int((R['h']<(1514764800-1609459200)//3600).sum()),flush=True)
