import numpy as np,pandas as pd,sys
R_='/home/claude/scalp/'
COINS='BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT 1000PEPE SUI ENA ARB FET'.split(); L=64
G0=1609459200; N5=(1798156800-G0)//300   # 2021-01-01 .. 2026-12-25 00:00
def raw(c):
    A=np.load(f'{R_}k5/{c}.npy'); j=((A[:,0]/1000-G0)//300).astype(int); k=(j>=0)&(j<N5); X=np.full((N5,6),np.nan); X[j[k]]=A[k,1:7]; f=np.flatnonzero(np.isfinite(X[:,3])); return X,f[0]
def bars(X,tf):
    q=tf//5; n=len(X)//q*q; Y=X[:n].reshape(-1,q,6); import warnings; warnings.simplefilter('ignore')
    ok=np.isfinite(Y[:,:,3]).all(1); return np.c_[Y[:,0,0],np.nanmax(Y[:,:,1],1),np.nanmin(Y[:,:,2],1),Y[:,-1,3],np.nansum(Y[:,:,4],1),np.nansum(Y[:,:,5],1)],ok
def chans(B,ok,Bb):
    """Канали на свічку, без майбутнього: рух, верх, низ, тіло, обсяг, дельта, рух BTC — усе в одиницях звичної волатильності монети."""
    o,h,l,c,v,tb=B.T; lc=np.log(c); r=np.diff(lc,prepend=np.nan); s=np.sqrt(pd.Series(r*r).ewm(span=200,min_periods=100).mean()).shift(1).values; vm=pd.Series(v).ewm(span=200,min_periods=100).mean().shift(1).values
    bl=np.log(Bb[:,3]); br=np.diff(bl,prepend=np.nan); bs=np.sqrt(pd.Series(br*br).ewm(span=200,min_periods=100).mean()).shift(1).values
    pc=np.r_[np.nan,lc[:-1]]
    F=np.stack([r/s,(np.log(h)-lc)/s,(np.log(l)-lc)/s,(lc-np.log(o))/s,np.log1p(v/(vm+1e-9))-.69,(2*tb/(v+1e-9)-1)*4,br/bs],1); F=np.clip(F,-8,8); F[~ok]=np.nan; return F.astype('f4'),s,lc
def build(tf,H,stride=1):
    """X-індекси та цілі для всіх монет. Повертає список словників на монету."""
    bb,_=bars(raw('BTC')[0],tf); out=[]
    for ci,c in enumerate(COINS):
        X,_=raw(c); B,ok=bars(X,tf); F,s,lc=chans(B,ok,bb); n=len(F); good=np.isfinite(F).all(1); g=np.convolve(good.astype(int),np.ones(L,int),'full')[:n]==L; i=np.arange(L,n-max(H)); i=i[g[i]&(i%stride==0)]
        y=np.stack([(lc[i+h]-lc[i]) for h in H],1); k=np.isfinite(y).all(1); i=i[k]; y=y[k]; out.append(dict(c=ci,F=np.nan_to_num(F),i=i,y=(y*1e4).astype('f4'),s=(s[i]*1e4).astype('f4'),t=(G0+(i+1)*tf*60).astype('i8')))
    return out
