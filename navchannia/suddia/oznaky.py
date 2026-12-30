"""Канонічні ознаки судді: ЛИШЕ годинні свічки (ті самі, що вже завантажує додаток), дельта, OI, фандинг, оцінка ШІ. Мітки — за 5-хв свічками."""
from g1 import *
import zipfile
H=N5//12
def hourly(X):
    o,h,l,c,v,dl,oi=X.T; r=lambda x:x.reshape(-1,12); return r(o)[:,0].copy(),np.nanmax(r(h),1),np.nanmin(r(l),1),r(c)[:,-1].copy(),r(v).sum(1),r(dl).sum(1),r(oi)[:,-1].copy()
def feats(ho,hh,hl,hc,hv,hd,hq,fund,ai,bt,br,mk,h0hour=0,dv=None):
    """Усі масиви — годинні. bt — ln BTC, br — частка монет, що ростуть (вікно→масив), mk — накопичений середній рух ринку. Повертає словник ознак для LONG і волатильність."""
    dv=hv if dv is None else dv; lh=np.log(hc); n=len(hc); r1=np.diff(lh,prepend=lh[0]); V=R_(np.abs(r1),72)*np.sqrt(24)+1e-9; f={}; dz=lambda x,w:lagv(x,w)/(V*np.sqrt(w/24))
    f['n vol']=V
    for w,nm in((1,'1г'),(4,'4г'),(24,'1д'),(168,'7д'),(720,'30д')): f['s рух '+nm]=dz(lh,w); f['s BTC '+nm]=dz(bt,w)
    q=np.log(np.where(hq>0,hq,np.nan))
    for w,nm in((1,'1г'),(4,'4г'),(24,'1д'),(168,'7д')): f['n OI '+nm]=lagv(q,w)
    va=R_(hv,168)+1e-9
    for w,nm in((1,'1г'),(4,'4г'),(24,'1д')): f['n об\'єм '+nm]=np.log((R_(hv,w) if w>1 else hv)/va+1e-6)
    for w,nm in((1,'1г'),(4,'4г'),(24,'1д'),(168,'7д')): f['s дельта '+nm]=(R_(hd,w)/(R_(dv,w)+1e-9)) if w>1 else hd/(dv+1e-9)
    f['s EMA200 4г']=(lh-np.log(EM(hc,800)))/V; f['s BTC EMA200']=(bt-np.log(EM(np.exp(bt),800)))/V; f['s EMA50 1г']=(lh-np.log(EM(hc,50)))/V
    for w,nm in((24,'доби'),(168,'тижня'),(720,'місяця')): a=R_(hh,w,'max');b=R_(hl,w,'min'); f['p місце в діапазоні '+nm]=(hc-b)/(a-b+1e-12); f['n ширина діапазону '+nm]=np.log(a/b)/V
    tp=(hh+hl+hc)/3
    for w,nm in((24,'доби'),(168,'тижня')): f['s VWAP '+nm]=np.log(hc/(R_(tp*hv,w)/(R_(hv,w)+1e-12)))/V
    for w,nm in((1,'1г'),(4,'4г'),(24,'1д'),(168,'7д')): f['p монет росте '+nm]=br[w]
    f['s оцінка ШІ']=ai; f['s фандинг']=pd.Series(np.where(fund!=0,fund,np.nan)).ffill(limit=12).values*1e4; t=np.arange(n)+1+h0hour; f['n година']=(t%24).astype(float); f['n день']=((t//24+4)%7).astype(float)
    pc=np.r_[hc[0],hc[:-1]]; tr=np.maximum(hh-hl,np.maximum(abs(hh-pc),abs(hl-pc)))
    for k in(14,56):
        u=WM(np.maximum(r1,0),k);w=WM(np.maximum(-r1,0),k); f[f'i p RSI {k}']=u/(u+w+1e-12); at=WM(tr,k); up=np.maximum(np.diff(hh,prepend=hh[0]),0);dn=np.maximum(-np.diff(hl,prepend=hl[0]),0); a1=WM(np.where(up>dn,up,0),k)/at;a2=WM(np.where(dn>up,dn,0),k)/at; dx=(a1-a2)/(a1+a2+1e-12); f[f'i s DI {k}']=dx; f[f'i n ADX {k}']=WM(abs(dx),k)
        m=R_(hc,k+6); sd=R_(hc,k+6,'std'); f[f'i s Боллінджер {k}']=(hc-m)/(sd+1e-12); z=np.log(sd/m); f[f'i n ширина Боллінджера {k}']=z-np.log(R_(sd/m,480)); mf=tp*hv; d2=np.diff(tp,prepend=tp[0]); a3=R_(np.where(d2>0,mf,0),k);a4=R_(np.where(d2<0,mf,0),k); f[f'i p MFI {k}']=a3/(a3+a4+1e-12); f[f'i n ATR {k}']=np.log(at/hc)-np.log(R_(at/hc,720))
    a14=WM(tr,14); mc=EM(hc,48)-EM(hc,104); f['i s MACD']=(mc-EM(mc,36))/a14; f['i s EMA 9/21']=(EM(hc,9)-EM(hc,21))/a14; av=R_(abs(r1),720)
    for w in(24,96): f[f'i s розбіжність дельти {w}г']=5*R_(hd,w)/(R_(dv,w)+1e-9)-lagv(lh,w)/(av*np.sqrt(w))
    f['i n кореляція з BTC']=pd.Series(r1).rolling(168).corr(pd.Series(np.diff(bt,prepend=bt[0]))).values
    for w,nm in((24,'1д'),(168,'7д')): f['i s сила до ринку '+nm]=(lagv(lh,w)-lagv(mk,w))/(V*np.sqrt(w/24))
    bw=(np.minimum(ho,hc)-hl)-(hh-np.maximum(ho,hc)); f['i s тіні 12г']=R_(bw,12)/(R_(hh-hl,12)+1e-12); f['i s ефективність 1д']=lagv(lh,24)/(R_(abs(r1),24)*24+1e-12)
    return f,V
if __name__=='__main__':
    z0=time.time(); HX=[]; first=[]; 
    for k in T20: X,a=load(k); HX.append(hourly(X)); first.append(a)
    L=np.array([np.log(z[3]) for z in HX]); br={}
    for w in(1,4,24,168): d=np.full_like(L,np.nan); d[:,w:]=L[:,w:]-L[:,:-w]; br[w]=np.where(np.isnan(d).all(0),np.nan,np.nansum(d>0,0)/np.maximum(1,(~np.isnan(d)).sum(0)))
    mk=np.cumsum(np.nan_to_num(np.nanmean(np.diff(L,axis=1,prepend=L[:,:1]),0))); hi=np.arange(24*32,H-25); E=(hi+1)*12-1; FE=[];VO=[];LA=[]
    for ci,k in enumerate(T20):
        fd=np.nan_to_num(F[ci])[:H]; fd=np.r_[fd,np.zeros(H-len(fd))]; ai=np.full(H,np.nan); ai[:len(S)]=S[:H,ci]; f,V=feats(*HX[ci],fd,ai,L[0],br,mk); NM=list(f); x=np.stack([np.asarray(f[n],float)[hi] for n in NM],1).astype('f4'); ok=E>first[ci]+9000; x[~ok]=np.nan; v=np.where(ok,V[hi],np.nan); X,_=load(k); o,h,l,c=X[:,:4].T; FE.append(x);VO.append(v.astype('f4')); LA.append(lab(o,h,l,c,E,v,4800)); print(k,round(time.time()-z0),flush=True)
    np.savez('o.npz',X=np.stack(FE),V=np.stack(VO),E=E,NM=np.array(NM)); np.save('oy.npy',np.stack(LA)); print(len(NM),NM)
