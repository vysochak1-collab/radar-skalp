from st6 import *; from str import base as bs
import strk
@nb.njit(cache=True,error_model='numpy')
def dv(o,h,l,c,v,d):
    a,mv,md,ema=bs(h,l,c,v,d); n=len(c); out=[(0.,)*6]; out.pop(); L=np.full(8,-99)
    for i in range(260,n):
        A=a[i]; m=l[i-20:i].min(); k=i-20+np.argmin(l[i-20:i]); t=c[i]/ema[i]-1
        # LONG-версія (SHORT — дзеркально): новий мінімум на меншому об'ємі, ніж попередній мінімум
        if l[i]<m and i-k>=5 and v[i-1]+v[i]<.6*(v[k-1]+v[k]) and i-L[0]>5: L[0]=i; out.append((10.,float(i),l[i]-.2*A,h[i-20:i].max(),v[i]/mv[i],t))
        # різка протилежна дельта на екстремумі
        if l[i]<m and d[i]>3*md[i] and i-L[1]>5: L[1]=i; out.append((11.,float(i),l[i]-.2*A,h[i-20:i].max(),v[i]/mv[i],t))
        # великий кластер біля низу боковика в тренді вгору
        if c[i]>ema[i] and ema[i]>ema[i-20]:
            lo=l[i-23:i+1].min(); hi=h[i-23:i+1].max()
            if (hi-lo)<6*A and (c[i]-lo)<.35*(hi-lo) and v[i]>=3*mv[i] and i-L[2]>5: L[2]=i; out.append((12.,float(i),lo-.2*A,hi,v[i]/mv[i],t))
        # тест рівня як підтримки зі зростанням об'єму
        p=h[i-40:i-10].max(); q=h[i-10:i].max()
        if q>p+.5*A and l[i]<=p+.2*A and c[i]>p and c[i]>o[i] and v[i]>v[i-1]>v[i-2] and i-L[3]>5: L[3]=i; out.append((13.,float(i),l[i-2:i+1].min()-.3*A,q,v[i]/mv[i],t))
    return out
NM={10:'дивергенція об\'єму на екстремумі',11:'різка зустрічна дельта на екстремумі',12:'великий кластер унизу боковика за трендом',13:'тест рівня зі зростанням об\'єму'}
@nb.njit(cache=True)
def oiexit(O,H,L,C,Q,e,sd,pct,drop,step,hold):
    """Вихід автора: інтерес упав на drop від максимуму після входу (перевірка на закритті ТФ) або стоп pct."""
    p=C[e]; S=p*(1-sd*pct); mx=Q[e]
    for j in range(e+1,min(e+hold,len(C))):
        lo=L[j] if sd>0 else H[j]
        if sd*(lo-S)<=0: return sd*((S if sd*(O[j]-S)>0 else O[j])/p-1)
        if (j-e)%step==0:
            mx=max(mx,Q[j])
            if Q[j]<mx*(1-drop): return sd*(C[j]/p-1)
    return sd*(C[min(e+hold,len(C)-1)]/p-1)
@nb.njit(cache=True)
def retest(O,H,L,C,e,sd,lvl,st,rr,wait,hold):
    """Лімітка на рівні виходу (перший відкат), стоп структури. nan — не налило."""
    for j in range(e+1,min(e+wait,len(C))):
        lo=L[j] if sd>0 else H[j]
        if sd*(lo-lvl)<=0:
            p=lvl; R=sd*(p-st)/p
            if not R>.003: return np.nan
            for k in range(j,min(j+hold,len(C))):
                lo=L[k] if sd>0 else H[k]; hi=H[k] if sd>0 else L[k]
                if sd*(lo-st)<=0: return (sd*(st/p-1)-.0009)/R
                if k>j and sd*(hi/p-1)>=rr*R: return rr-.0009/R
            return (sd*(C[min(j+hold,len(C)-1)]/p-1)-.0009)/R
    return np.nan
al=[];px=pd.read_parquet('evk.parquet'); px=px[(px.s==3)&(px.tf==4)&(px.p2>=2)].copy(); ex=[]
for ci,k in enumerate(T20):
    X,a=load(k); Y=X.copy(); Y[:,0]=1/X[:,0];Y[:,1]=1/X[:,2];Y[:,2]=1/X[:,1];Y[:,3]=1/X[:,3];Y[:,5]=-X[:,5]
    for sd,Z in((1,X),(-1,Y)):
        for tf,q in((1,3),(3,12),(4,48)):
            s,(o,h,l,c,v,dd,oi)=agg(Z,a,q); E=np.array(dv(o,h,l,c,v,dd))
            if not len(E): continue
            e5=s+(E[:,1].astype(int)+1)*q-1; R=np.array([walk(X[:,0],X[:,1],X[:,2],X[:,3],e,sd,st if sd>0 else 1/st,tg if sd>0 else 1/tg,.025 if tf>3 else .015,RR,q*100,q*20) for e,st,tg in zip(e5,E[:,2],E[:,3])]); f=pd.DataFrame(E,columns='s i stop tg vr tr'.split()); f[RC]=R; f['e']=e5; f['tf']=tf; f['coin']=ci; f['risk']=np.abs(E[:,2]/(X[e5,3] if sd>0 else 1/X[e5,3])-1); f['pct']=.025 if tf>3 else .015; al.append(f)
    g=px[px.coin==ci]
    for r in g.itertuples():
        e=int(r.e); sd=int(r.sd); st=r.stop if sd>0 else 1/r.stop; lv=X[e,3]/(1+r.p3/100) if sd>0 else X[e,3]*(1+r.p3/100); w=X[e-6*48+1:e+1]; s6=w[:,2].min() if sd>0 else w[:,1].max()
        ex.append((e,ci,r.p1,*[(oiexit(X[:,0],X[:,1],X[:,2],X[:,3],X[:,6],e,sd,.025,z,48,48*100)-r_c)/.025 for z,r_c in((.03,.0009),(.05,.0009),(.1,.0009))],retest(X[:,0],X[:,1],X[:,2],X[:,3],e,sd,lv,s6*(1-sd*.002),5.,48*12,48*100),(r.m3-.0009)/.025,(r.mt-.0009)/.025))
d=pd.concat(al); d['yr']=(pd.Timestamp('2021')+pd.to_timedelta(d.e*5,unit='m')).dt.year; d['wk']=(d.e//2016).astype(int); d['cost']=5e-4+2*fee[d.coin]; d=d[(d.risk>.001)&(d.risk<.5)]
for s in NM:
    for tf in(1,3,4):
        x=d[(d.s==s)&(d.tf==tf)]; print(f'{NM[s]:44s}{TN[tf]:5s} n{len(x):6d}',' '.join(f'{c} {r[2]:+.2f}/{r[4]:+.2f}({r[6]:+.1f})' for c in('r1','r3','rt','rg','m3','mt') if (r:=row(x,c))))
x=pd.DataFrame(ex,columns='e c oi OI−3% OI−5% OI−10% ретест5R тейк3R тримати'.split()); print('ПРОШТОВХУВАННЯ 4год: вихід по OI та вхід на ретесті, у R стопа 2.5% (ретест — у R структури)',len(x))
for n,m in(('усі',x.oi>-9),('OI≥5%',x.oi>=.05)): 
    y=x[m]; o=(y.e<YHS) if 0 else (y.e<105120*4+288); print(n,' '.join(f'{k} {y[k][o].mean():+.2f}/{y[k][~o].mean():+.2f} (n{y[k].notna().sum()})' for k in x.columns[3:]))
