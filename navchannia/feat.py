import sys; sys.path.insert(0,'/home/claude/scalp/ai')
import numpy as np,numba as nb,pandas as pd,warnings; warnings.simplefilter('ignore')
from data import COINS,G0,raw,N5
D='/home/claude/scalp/ai/v2/d/'; N=N5//12
# індикатори однієї шкали. s — ті, що перевертаються разом із графіком; u — що ні
IS='rsi14 rsi7 stoch stochd macdh macd di cci mfi bb ema9 ema21 ema50 ema200 don20 don55 roc6 cmf obv aroon trix stdir stdist tenkij cloud vwap psar slope vortex body wick fvg sweep streak'.split(); IU='adx atrr bbw chop volr fvgs rng atrp'.split()
@nb.njit(cache=True)
def ind(o,h,l,c,v):
    n=len(c); S=np.full((n,34),np.nan); U=np.full((n,8),np.nan); K=60
    e9=e21=e50=e200=e12=e26=sg=c[0]; sg=0.; t1=t2=t3=c[0]; up=dn=up7=dn7=0.; atr=h[0]-l[0]; atr50=atr; pdm=mdm=0.; adx=0.; bwm=0.
    st=0.; sd=1; fu=1e300; fl=-1e300; ps=l[0]; pd_=1; ep=h[0]; af=.02
    kh=np.zeros(3)
    for i in range(1,n):
        a=2/10.; e9+=a*(c[i]-e9); e21+=2/22.*(c[i]-e21); e50+=2/51.*(c[i]-e50); e200+=2/201.*(c[i]-e200); e12+=2/13.*(c[i]-e12); e26+=2/27.*(c[i]-e26); m=e12-e26; sg+=.2*(m-sg)
        t1+=2/16.*(c[i]-t1); t2+=2/16.*(t1-t2); p3=t3; t3+=2/16.*(t2-t3)
        x=c[i]-c[i-1]; g=max(x,0.); b=max(-x,0.); up+=(g-up)/14; dn+=(b-dn)/14; up7+=(g-up7)/7; dn7+=(b-dn7)/7
        tr=max(h[i]-l[i],max(abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))); atr+=(tr-atr)/14; atr50+=(tr-atr50)/50
        um=h[i]-h[i-1]; dm=l[i-1]-l[i]; pdm+=((um if um>dm and um>0 else 0.)-pdm)/14; mdm+=((dm if dm>um and dm>0 else 0.)-mdm)/14; dx=abs(pdm-mdm)/(pdm+mdm+1e-300); adx+=(dx-adx)/14
        # supertrend 10,3 (на тому ж ATR14)
        mid=(h[i]+l[i])/2; bu=mid+3*atr; bl=mid-3*atr; fu=bu if (bu<fu or c[i-1]>fu) else fu; fl=bl if (bl>fl or c[i-1]<fl) else fl
        if sd==1 and c[i]<fl: sd=-1
        elif sd==-1 and c[i]>fu: sd=1
        st=fl if sd==1 else fu
        # parabolic SAR
        ps+=af*(ep-ps)
        if pd_==1:
            if l[i]<ps: pd_=-1; ps=ep; ep=l[i]; af=.02
            elif h[i]>ep: ep=h[i]; af=min(af+.02,.2)
        else:
            if h[i]>ps: pd_=1; ps=ep; ep=h[i]; af=.02
            elif l[i]<ep: ep=l[i]; af=min(af+.02,.2)
        if i<K: 
            if i>=20: q=c[i-19:i+1]; w=q.std()/atr; bwm=w if i==20 else bwm+2/51.*(w-bwm)
            continue
        A=atr+1e-300; s=S[i]; u=U[i]
        s[0]=(up/(up+dn+1e-300)-.5)*4; s[1]=(up7/(up7+dn7+1e-300)-.5)*4
        k=np.zeros(3)
        for j in range(3): hh=h[i-j-13:i-j+1].max(); ll=l[i-j-13:i-j+1].min(); k[j]=(c[i-j]-ll)/(hh-ll+1e-300)-.5
        s[2]=2*k[0]; s[3]=2*(k[0]-k.mean()); s[4]=(m-sg)/A; s[5]=m/A; s[6]=(pdm-mdm)/(pdm+mdm+1e-300)
        tp=(h[i-19:i+1]+l[i-19:i+1]+c[i-19:i+1])/3; tm=tp.mean(); s[7]=(tp[-1]-tm)/(.015*np.abs(tp-tm).mean()+1e-300)/100
        pf=nf=0.
        for j in range(i-13,i+1):
            a1=h[j]+l[j]+c[j]; a0=h[j-1]+l[j-1]+c[j-1]
            if a1>a0: pf+=a1*v[j]
            elif a1<a0: nf+=a1*v[j]
        s[8]=2*(pf/(pf+nf+1e-300)-.5)
        q=c[i-19:i+1]; mu=q.mean(); sdv=q.std()+1e-300; s[9]=(c[i]-mu)/sdv/2; w=sdv/atr; bwm+=2/51.*(w-bwm)
        s[10]=(c[i]-e9)/A; s[11]=(c[i]-e21)/A; s[12]=(c[i]-e50)/A/2; s[13]=(c[i]-e200)/A/4
        hh=h[i-19:i+1].max(); ll=l[i-19:i+1].min(); s[14]=2*((c[i]-ll)/(hh-ll+1e-300)-.5); h5=h[i-54:i+1].max(); l5=l[i-54:i+1].min(); s[15]=2*((c[i]-l5)/(h5-l5+1e-300)-.5)
        s[16]=(c[i]-c[i-6])/A/2.5
        cm=0.;vs=0.;ob=0.;pv=0.
        for j in range(i-19,i+1): r=h[j]-l[j]; cm+=((2*c[j]-h[j]-l[j])/r if r>0 else 0.)*v[j]; vs+=v[j]; ob+=v[j]*(1 if c[j]>c[j-1] else (-1 if c[j]<c[j-1] else 0)); pv+=(h[j]+l[j]+c[j])/3*v[j]
        vs+=1e-300; s[17]=2*cm/vs; s[18]=2*ob/vs
        ih=il=0; mh=-1e300; ml=1e300
        for j in range(26):
            if h[i-j]>mh: mh=h[i-j]; ih=j
            if l[i-j]<ml: ml=l[i-j]; il=j
        s[19]=(il-ih)/25.; s[20]=(t3-p3)/A*5; s[21]=sd; s[22]=(c[i]-st)/A/3
        tk=(h[i-8:i+1].max()+l[i-8:i+1].min())/2; kj=(h[i-25:i+1].max()+l[i-25:i+1].min())/2; s[23]=(tk-kj)/A
        sa=((h[i-8-25:i-24].max()+l[i-8-25:i-24].min())/2+(h[i-50:i-24].max()+l[i-50:i-24].min())/2)/2; sb=(h[max(0,i-76):i-24].max()+l[max(0,i-76):i-24].min())/2; s[24]=(c[i]-(sa+sb)/2)/A/3
        s[25]=(c[i]-pv/vs)/A; s[26]=(c[i]-ps)/A/2
        sx=0.
        for j in range(20): sx+=(j-9.5)*q[j]
        s[27]=sx/665.*20/A/3
        vp=vm=trs=0.
        for j in range(i-13,i+1): vp+=abs(h[j]-l[j-1]); vm+=abs(l[j]-h[j-1]); trs+=max(h[j]-l[j],max(abs(h[j]-c[j-1]),abs(l[j]-c[j-1])))
        s[28]=2*(vp-vm)/(trs+1e-300); s[29]=(c[i]-o[i])/A; s[30]=((h[i]-max(o[i],c[i]))-(min(o[i],c[i])-l[i]))/A
        # найближчі незакриті FVG за 30 свічок
        du=dd=1e300; mxh=-1e300; mnl=1e300
        for j in range(i,i-29,-1):
            # розрив між j-2 і j: ведмежий вище ціни, бичачий нижче
            if j<i: mxh=max(mxh,h[j+1]); mnl=min(mnl,l[j+1])
            if l[j-2]>h[j] and mxh<l[j-2]: e=max(max(mxh,h[j]),c[i]); du=min(du,(e-c[i])/A)
            if h[j-2]<l[j] and mnl>h[j-2]: e=min(min(mnl,l[j]),c[i]); dd=min(dd,(c[i]-e)/A)
        fu_=np.exp(-du/2) if du<1e200 else 0.; fd_=np.exp(-dd/2) if dd<1e200 else 0.; s[31]=fu_-fd_
        p2h=h[i-20:i].max(); p2l=l[i-20:i].min(); s[32]=(1. if l[i]<p2l and c[i]>p2l else 0.)-(1. if h[i]>p2h and c[i]<p2h else 0.)
        k_=0
        for j in range(i,i-8,-1):
            z=1 if c[j]>o[j] else (-1 if c[j]<o[j] else 0)
            if z==0 or (k_!=0 and z*k_<0): break
            k_+=z
        s[33]=k_/4.
        u[0]=adx*2-.5; u[1]=np.log(atr/atr50+1e-300); u[2]=np.log(w/(bwm+1e-300)+1e-300); hh=h[i-13:i+1].max(); ll=l[i-13:i+1].min(); u[3]=(np.log(trs/(hh-ll+1e-300))/np.log(14.)-.5)*4; u[4]=np.log(v[i]*20/vs+1e-3); u[5]=fu_+fd_; u[6]=np.log((h[i]-l[i])/A+.05); u[7]=np.log(A/c[i])+4.5
    return S,U
def agg(X,q):   # X[N,5] годин → для кожної години свічка q годин, що нею закінчується; рахуємо q зсунутих рядів
    n=len(X); S=np.full((n,34),np.nan,'f4'); U=np.full((n,8),np.nan,'f4'); ok=np.flatnonzero(np.isfinite(X[:,3])); 
    if not len(ok): return S,U
    a0=ok[0]
    for of in range(q):
        Y=X[a0+of:]; m=len(Y)//q; Y=Y[:m*q].reshape(m,q,5); s,u=ind(Y[:,0,0].copy(),Y[:,:,1].max(1),Y[:,:,2].min(1),Y[:,-1,3].copy(),Y[:,:,4].sum(1)); e=a0+of+np.arange(m)*q+q-1; S[e]=s; U[e]=u
    return S,U
def zs(x,n,mp): e=pd.Series(x).ewm(span=n,min_periods=mp); return ((x-e.mean().values)/(e.std().values+1e-9))
def dif(x,k): y=np.full(len(x),np.nan); y[k:]=x[k:]-x[:-k]; return y
def base(c,src):
    if src=='bn': X,_=raw(c); Y=X[:N*12].reshape(N,12,6); Z=np.c_[Y[:,0,0],np.nanmax(Y[:,:,1],1),np.nanmin(Y[:,:,2],1),Y[:,-1,3],np.nansum(Y[:,:,4],1),np.nansum(Y[:,:,5],1)]; f=pd.Series(Z[:,3]).ffill().values; m=~np.isfinite(Z[:,:4]).all(1); Z[m,:4]=f[m][:,None]; return Z
    X=np.load(D+f'mx_{c}.npy')[:N]; f=pd.DataFrame(X[:,:4]).ffill(limit=6); m=np.isnan(X[:,3]); X=X.copy(); 
    for q in range(4): X[m,q]=f[3].values[m]
    X[m&np.isfinite(X[:,3]),4]=0; return np.c_[X,X[:,4]*np.nan]
def history(src='mx',a=0,b=None):
    """Сирі погодинні дані всіх джерел за проміжок [a,b) годин від 2021-01-01."""
    b=b or N; X={}
    for c in COINS:
        P=base(c,src); f=np.load(f'/home/claude/scalp/k5/f_{c}.npy'); jf=((f[:,0]/1000-G0)//3600).astype(int); k=(jf>=0)&(jf<N); fr=np.full(N,np.nan); fr[jf[k]]=f[k,1]*1e4
        o5=np.load(f'/home/claude/scalp/k5/oi_{c}.npy'); O=pd.DataFrame(np.where(o5>0,np.log(np.where(o5>0,o5,1)),np.nan)); E=np.arange(N)*12+11; M=O.ffill(limit=24).values[E][:,:4]; tk=np.log(O[4].pipe(np.exp).clip(.05,20)).rolling(12,min_periods=4).mean().values[E]
        X[c]=dict(P=P[a:b],spot=np.load(f'/home/claude/scalp/sp1h/{c}.npy')[:N][a:b],mark=np.load(D+f'mx_{c}.npy')[:N,3][a:b],idx=np.load(D+f'idx_{c}.npy')[:N][a:b],fund=fr[a:b],met=np.c_[M,tk][a:b])
    X['dvol']=np.load(D+'dvol_BTC.npy')[:N][a:b]; X['fng']=np.load(D+'fng.npy')[:N][a:b]; return X
def feats(X,h0):
    """Показники для кожної монети й години. h0 — номер першої години від 2021-01-01."""
    P={c:X[c]['P'] for c in COINS}; n=len(P['BTC']); lc=np.stack([np.log(P[c][:,3]) for c in COINS],1); r=np.diff(lc,axis=0,prepend=np.nan); sg=np.stack([np.sqrt(pd.Series(r[:,i]**2).ewm(span=400,min_periods=200).mean().values) for i in range(16)],1); sh=np.r_[np.full((1,16),np.nan),sg[:-1]]
    HR=(1,4,12,24,72,168,336); R={h:np.stack([dif(lc[:,i],h)/(sh[:,i]*np.sqrt(h)) for i in range(16)],1) for h in HR}; mk={h:np.nanmean(R[h],1) for h in HR}
    dv=pd.Series(X['dvol']).ffill(limit=6).values; fg=(X['fng']-50)/25; T=h0+np.arange(n)+1; hr=T%24; dw=((T//24)+4)%7
    for i,c in enumerate(COINS):
        W=X[c]; V=P[c]; A=[];nA=[];B=[];nB=[]
        for q,nm in((1,'1г'),(4,'4г'),(24,'1д')): S,U=agg(V[:,:5],q); A.append(S);nA+=[f'{a} {nm}' for a in IS];B.append(U);nB+=[f'{a} {nm}' for a in IU]
        s=[];ns=[];u=[];nu=[]
        def sa(k,x): s.append(x);ns.append(k)
        def ua(k,x): u.append(x);nu.append(k)
        for h in HR: sa(f'рух {h}г',R[h][:,i])
        for h in(1,4,24,72): sa(f'BTC {h}г',R[h][:,0]); sa(f'ETH {h}г',R[h][:,1]); sa(f'ринок {h}г',mk[h])
        for h in(4,24,72,168): sa(f'відносно ринку {h}г',R[h][:,i]-mk[h])
        ua('волатильність BTC',np.log(sh[:,0])+5); ua('волатильність монети',np.log(sh[:,i])+5); ua('волатильність зараз/звична',np.log(np.sqrt(pd.Series(r[:,i]**2).rolling(24).mean().values)/sh[:,i]))
        ua("зв'язок з BTC",pd.Series(r[:,i]).rolling(168,min_periods=100).corr(pd.Series(r[:,0])).values if i else np.ones(n))
        for k,x in(('год sin',np.sin(hr*np.pi/12)),('год cos',np.cos(hr*np.pi/12)),('день sin',np.sin(dw*2*np.pi/7)),('день cos',np.cos(dw*2*np.pi/7))): ua(k,x)
        Q=W['spot']; sv=pd.Series(Q[:,4]); sd=pd.Series(2*Q[:,5]-Q[:,4]); pv=pd.Series(V[:,4])
        for h in(1,4,24): sa(f'спот-дельта {h}г',5*(sd.rolling(h).sum()/(sv.rolling(h).sum()+1e-9)).values)
        ua('спот обсяг',np.log(sv.rolling(4).sum()/(4*sv.ewm(span=400,min_periods=200).mean().shift(1))+1e-2).values); ua('спот/ферч',zs(np.log((sv.rolling(24).sum()+1)/(pv.rolling(24).sum()+1)).values,400,200))
        pr=pd.Series(np.clip((W['mark']/W['idx']-1)*1e4,-60,60)); m24=pr.rolling(24,min_periods=12).mean(); sa('премія',pr.values/10); sa('премія 24г',m24.values/10); sa('премія зміна',(pr-m24).values/10)
        fr=pd.Series(W['fund']); fr3=fr.dropna().rolling(9,min_periods=3).mean().reindex(range(n)).ffill(limit=24).values; fr=fr.ffill(limit=24).values; sa('фандинг',np.clip(fr-1,-15,15)/3); sa('фандинг 3д',np.clip(fr3-1,-15,15)/3)
        M=W['met']; oi=M[:,0]; so=np.sqrt(pd.Series(dif(oi,1)**2).ewm(span=400,min_periods=100).mean()).shift(1).values
        for h in(1,4,24,72): x=np.clip(dif(oi,h)/(so*np.sqrt(h)),-6,6); ua(f'OI {h}г',x); sa(f'OI×рух {h}г',x*np.clip(R[h][:,i],-2,2))
        for k,j in(('топ-рахунки',1),('топ-позиції',2),('натовп',3)): x=M[:,j]; sa(k+' рівень',zs(x,400,200)); sa(k+' 4г',dif(x,4)*10); sa(k+' 24г',dif(x,24)*5)
        x=M[:,4]; sa('тейкери 1г',x*3); sa('тейкери 4г',pd.Series(x).rolling(4,min_periods=2).mean().values*5)
        ua('DVOL',np.log(dv)-4); ua('DVOL 24г',dif(np.log(dv),24)*10); sa('страх/жадібність',fg); sa('страх/жадібність 7д',dif(fg,168))
        yield c,np.clip(np.concatenate(A+[np.stack(s,1)],1),-8,8),np.clip(np.concatenate(B+[np.stack(u,1)],1),-8,8),sg[:,i]*1e4,lc[:,i],nA+ns,nB+nu
def build(src):
    import json
    for c,FS,FU,s,lc,ns,nu in feats(history(src),0):
        y=np.stack([np.r_[lc[h:]-lc[:-h],np.full(h,np.nan)] for h in(1,4,12,24)],1)*1e4; np.savez(f'f_{src}_{c}.npz',S=FS.astype('f2'),U=FU.astype('f2'),y=y.astype('f4'),s=s.astype('f4'))
    json.dump(dict(S=ns,U=nu),open(f'names_{src}.json','w'),ensure_ascii=False)
if __name__=='__main__':
    for q in sys.argv[1:]: build(q)
