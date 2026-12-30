from port import *; import port
hr=np.arange(len(S)); k=(hr+1+2)%24; X=S.astype('f8').copy(); X[~(k>=8)]=np.nan
Q=P.copy(); n=len(S)*12; j=np.arange(11,n-3,12); Q[:,j,3]=P[:,j+3,3]
def curves(risk):
    a=dict(slots=4,stop=4,flip=0,ltot=99,lpos=99,risk=risk,lnet=30*risk); port.P=P; full=sim(**a)[0]; port.P=Q; real=sim(Sx=X,**a)[0]; port.P=P; return full,real
h0=YH[2023]; mth=(np.datetime64('2021-01-01T00')+(np.arange(h0,min(len(S),YH[2027])-2)).astype('timedelta64[h]')).astype('datetime64[M]').astype(int); M=np.unique(mth)
def months(E): a=[]; p=1.; 
def mon(E):
    o=[];prev=E[0]
    for m in M: e=E[mth==m]; o.append((e[-1]/prev,(e/prev).min())); prev=e[-1]
    return np.array(o)
# політика: (частка місячного прибутку в роботу, частка від сейфа назад у роботу наприкінці року, варіант)
def policy(R,month=1.,year=None,hwm=False,refill=0.,target=None,skip=0,yprofit=None):
    w=1.;s=0.;peak=1.;tp=1.;dd=0.;ys=1.;paid=0.;mw=1.;hist=[]
    for i,(r,lo) in enumerate(R):
        tot0=w+s; low=w*lo+s; tp=max(tp,tot0); dd=max(dd,1-low/tp); w0=w; w*=r; g=w-w0
        base=max(0.,w-peak) if hwm else max(0.,g)
        if base>0 and month<1: t=base*(1-month); w-=t; s+=t
        peak=max(peak,w)
        if refill>0 and w<1-refill and s>0: t=min(s*.5,1-w); w+=t; s-=t
        if target is not None and s<target*w and month>=1 and g>0: pass
        if (i+1)%12==0:
            if year is not None: t=s*year; s-=t; w+=t; peak=max(peak,w)
            if yprofit is not None: p=max(0.,w-ys); t=p*(1-yprofit); w-=t; s+=t
            ys=w
        tp=max(tp,w+s); hist.append((w,s))
    return w+s,w,s,dd
PL={'усе в роботу (без сейфа)':dict(),'щомісяця 40/60':dict(month=.4),'щороку 70/30 від прибутку':dict(yprofit=.7),'ВАША: 40/60 + рік: 70% сейфа в роботу':dict(month=.4,year=.7),'40/60 + рік: 30% сейфа в роботу':dict(month=.4,year=.3),'щомісяця 60/40':dict(month=.6),'60/40 + рік 70%':dict(month=.6,year=.7),'50/50 + рік 50%':dict(month=.5,year=.5),'70/30':dict(month=.7),'80/20':dict(month=.8),'40/60 від нового максимуму':dict(month=.4,hwm=True),'60/40 від нового максимуму':dict(month=.6,hwm=True),'40/60 макс. + рік 70%':dict(month=.4,hwm=True,year=.7),'60/40 макс. + рік 50%':dict(month=.6,hwm=True,year=.5),'20/80':dict(month=.2),'увесь прибуток у сейф':dict(month=0.)}
if __name__=='__main__':
    for risk in(.01,.015,.02,.03):
        for nm,E in zip(('24/7','руками: сон 0–8, +15 хв'),curves(risk)): R=mon(E); a=stat(E); k=YH[2025]-h0; b=stat(E[k:]); print(f'ризик {100*risk:.1f}% {nm}: 4 роки ×{E[-1]:.1f}, просадка {100*a[1]:.0f}%; 25–26 {100*b[0]:+.0f}%/рік, просадка {100*b[1]:.0f}%')
    F_,E=curves(.02); R=mon(E); R2=R[24:]
    print('\nреальний хід 2023–2026 (ризик 2%, руками)'); 
    for n,p in PL.items(): t,w,s,dd=policy(R,**p); t2,w2,s2,d2=policy(R2,**p); print(f'{n:42s} разом ×{t:5.1f} (робота {w:4.1f}, сейф {s:4.1f}) просадка {100*dd:.0f}% | лише 25–26: ×{t2:.2f} (сейф {s2:.2f}) просадка {100*d2:.0f}%')
    rng=np.random.default_rng(0); 
    for lab,pool,adj in(('як у 2025–2026',R2,0.),('удвічі слабше за 2025–2026',R2,.5)):
        g=np.log(pool[:,0]); mu=g.mean(); q=pool.copy(); 
        if adj: f=np.exp(-mu*adj); q[:,0]*=f; q[:,1]=np.minimum(q[:,1]*f**.5,q[:,0])
        I=rng.integers(0,len(q),(4000,18,1))+np.arange(2); I=(I%len(q)).reshape(4000,36); print(f'\n4000 випадкових трирічок, {lab}: місяць у середньому {100*(q[:,0].mean()-1):+.1f}%'); 
        for n,p in PL.items():
            z=np.array([policy(q[i],**p) for i in I]); print(f'{n:42s} медіана ×{np.median(z[:,0]):.2f}, погані 10% ×{np.quantile(z[:,0],.1):.2f}, у мінусі {100*(z[:,0]<1).mean():.0f}%, просадка мед. {100*np.median(z[:,3]):.0f}% / погана {100*np.quantile(z[:,3],.9):.0f}%, сейф мед. {np.median(z[:,2]):.2f}')
