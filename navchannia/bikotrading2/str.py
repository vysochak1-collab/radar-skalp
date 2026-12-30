"""Стратегії BikoTrading із відео: засаджені, проштовхування, ліквідації, заколи, боковик за трендом, VWAP, агресивний об'єм, межі вчорашнього профілю."""
import sys; sys.path[:0]=['/home/claude/scalp/ai/v5','/home/claude/scalp/ai/rr','/home/claude/scalp/ai/v3','/home/claude/scalp/ai/v2','/home/claude/scalp/ai']
import numpy as np,numba as nb,pandas as pd,time,warnings; warnings.filterwarnings('ignore'); np.seterr(all='ignore')
K5='/home/claude/scalp/k5/'; T20='BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT 1000PEPE SUI ENA ARB FET ZEC TAO NEAR WLD'.split(); N5=628992; T0=1609459200000
def load(k):
    x=np.load(K5+k+'.npy'); t=((x[:,0]-T0)//300000).astype(int); m=(t>=0)&(t<N5); X=np.full((N5,7),np.nan); X[t[m],:6]=x[m][:,1:7]; f=pd.Series(X[:,3]).ffill().values; z=np.isnan(X[:,3]); X[z,:4]=f[z][:,None]; X[z,4:6]=0; X[:,5]=2*X[:,5]-X[:,4]
    q=np.load(K5+f'oi_{k}.npy')[:,0].astype('f8'); q[~(q>0)]=np.nan; X[:,6]=pd.Series(q).ffill(limit=24).values; return X,int(np.argmax(~np.isnan(f)))
def agg(X,a,q): s=-(-a//q)*q; n=(N5-s)//q; w=X[s:s+n*q].reshape(n,q,7); return s,(w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1),w[:,:,5].sum(1),w[:,-1,6].copy())
@nb.njit(cache=True,error_model='numpy')
def base(h,l,c,v,d):
    n=len(c); a=np.zeros(n);mv=np.full(n,np.nan);md=np.full(n,np.nan);ema=np.zeros(n);a[0]=h[0]-l[0];ema[0]=c[0]; s=0.;u=0.
    for i in range(1,n):
        a[i]=a[i-1]+(max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))-a[i-1])/14; ema[i]=ema[i-1]+(c[i]-ema[i-1])*2/201
    for i in range(n):
        if i>=50: mv[i]=s/50; md[i]=u/50
        s+=v[i];u+=abs(d[i])
        if i>=50: s-=v[i-50];u-=abs(d[i-50])
    return a,mv,md,ema
# колонки: стратегія, свічка входу, бік, стоп, ціль, p1..p6
@nb.njit(cache=True,error_model='numpy')
def swing(o,h,l,c,v,d,q,sg):
    """Для ТФ 30 хв, 1 год, 4 год. sg=+1 — рахуємо LONG на звичайних цінах; SHORT — на перевернутих (sg=−1, дельта теж із мінусом)."""
    a,mv,md,ema=base(h,l,c,v,d); n=len(c); out=[(0.,)*11]; out.pop(); last=np.full(12,-999)
    for i in range(260,n):
        A=a[i]; 
        if not A>0 or not q[i]>0: continue
        for w,kw in((12,3.6),(24,5.),(48,7.)):
            b=i-w+1; hi=h[b:i+1].max(); lo=l[b:i+1].min(); W=(hi-lo)/a[b]
            if W>kw or not q[b-1]>0: continue
            pos=(c[i]-lo)/(hi-lo+1e-300); g=q[i]/q[b-1]-1; mid=(hi+lo)/2; up=0.;dn=0.
            for z in range(b,i+1):
                x=q[z]-q[z-1]
                if x>0:
                    if c[z]>mid: up+=x
                    else: dn+=x
            sh=dn/(up+dn+1e-300)            # частка приросту інтересу в нижній половині
            p0=h[b-w:b].max(); p1=l[b-2*w:b].min(); imp=mid/p0-1; ris=mid/p1-1   # падіння чи ріст перед боковиком
            # 1. засаджені продавці → LONG від нижньої межі
            if g>=.03 and sh>=.6 and pos<=.35 and i-last[0]>w: last[0]=i; out.append((1.,float(i),lo-.2*A,p0,g,sh,imp,ris,float(w),(c[i]/ema[i]-1),pos))
            # 1б. те саме, вхід на зламі: ціна вийшла у верхню чверть боковика
            if g>=.03 and sh>=.6 and pos>=.75 and i-last[1]>w: last[1]=i; out.append((1.5,float(i),lo-.2*A,p0,g,sh,imp,ris,float(w),(c[i]/ema[i]-1),pos))
            # 5. боковик за трендом: вхід від нижньої межі
            if ris>=4*a[b]/c[b] and c[i]>ema[i] and ema[i]>ema[i-20] and pos<=.35 and c[i]>o[i] and i-last[2]>w//2: last[2]=i; out.append((5.,float(i),lo-.3*A,hi,g,sh,imp,ris,float(w),(c[i]/ema[i]-1),pos))
        # 3. проштовхування: база, вихід угору з приростом інтересу, ціна над об'ємом
        for w,kw in((48,7.),(96,10.),(180,14.)):
            if i-last[3]<=24: break
            fnd=False
            for m in(3,6,12):
                b=i-m-w
                if b<1 or not q[i-m]>0: continue
                hi=h[b:i-m+1].max(); lo=l[b:i-m+1].min()
                if (hi-lo)/a[i-m]>kw or c[i]<=hi: continue
                g=q[i]/q[i-m]-1; V=0.;S=0.
                for z in range(i-m+1,i+1): V+=v[z]; S+=v[z]*(h[z]+l[z]+c[z])/3
                if g>=.05 and c[i]>S/(V+1e-300): out.append((3.,float(i),lo,0.,g,V/m/mv[i],(c[i]/hi-1)*100,float(m),float(w),(c[i]/ema[i]-1),0.)); last[3]=i; fnd=True; break
            if fnd: break
        # 2. ліквідації: інтерес упав, велика дельта й об'єм, ціна різко вниз
        for m in(1,2,3):
            g=q[i]/q[i-m]-1; r=c[i]/c[i-m]-1; V=v[i-m+1:i+1].sum()/m; D=d[i-m+1:i+1].sum()/m
            if g<=-.03 and r<-2.5*a[i-m]/c[i-m] and V>=2.5*mv[i-m+1] and D<-2*md[i-m+1] and i-last[4]>12:
                last[4]=i; e=l[i-m+1:i+1].min(); t=(c[i-m]/ema[i-m]-1); out.append((2.,float(i),e-.5*A,c[i-m],g,V/mv[i],r,0.,0.,t,0.))
                # після боковика: 6–24 свічок без нового мінімуму, вузько
                for j in range(i+6,min(i+25,n)):
                    if l[i+1:j+1].min()<e: break
                    if (h[j-5:j+1].max()-l[j-5:j+1].min())<2.2*a[j] : out.append((2.5,float(j),e-.2*A,c[i-m],g,V/mv[i],r,0.,float(j-i),t,0.)); break
                break
    return out
@nb.njit(cache=True,error_model='numpy')
def intra(o,h,l,c,v,d,t0,per,VA,sg,q):
    """5- і 15-хв. t0 — номер 5-хв свічки початку масиву, per — свічок у добі. VA[день]=(VAL,POC,VAH,min,max) учора в цих цінах. LONG-версія."""
    a,mv,md,ema=base(h,l,c,v,d); n=len(c); out=[(0.,)*11]; out.pop(); q5=288//per; last=np.full(12,-999); pv=0.;vv=0.;ny=0.;nv=0.;ab=0;cn=0;abn=0;cnn=0; dop=0.; dhi=0.; push=np.full((1,5),0.)
    P_i=-1;P_lvl=0.;P_lo=0.;P_v=0.;P_d=0.
    for i in range(300,n):
        u=(t0//q5+i); day=u//per; k=u%per
        if k==0: pv=vv=ny=nv=0.;ab=cn=abn=cnn=0; dop=o[i]; dhi=h[i]
        tp=(h[i]+l[i]+c[i])/3; pv+=tp*v[i];vv+=v[i]; vw=pv/(vv+1e-300); cn+=1; ab+=c[i]>vw; dhi=max(dhi,h[i])
        nyk=int(13.5*per/24)
        if k==nyk: ny=nv=0.;abn=cnn=0
        if k>=nyk: ny+=tp*v[i];nv+=v[i]; cnn+=1; abn+=c[i]>ny/(nv+1e-300)
        A=a[i]
        if not A>0 or not md[i]>0: continue
        z=d[i]/md[i]; vr=v[i]/mv[i]; m=3; sd=0.;sv=0.
        for j in range(i-m+1,i+1): sd+=d[j]; sv+=v[j]
        zs=sd/(m*md[i]); lo6=l[i-5:i+1].min(); tr=c[i]/ema[i]-1
        # 6. тренд за VWAP: день над VWAP, тест, продажі без результату
        if cn>=per//8 and ab>=.85*cn and l[i]<=vw+.1*A and c[i]>vw and c[i-1]>vw-.3*A and i-last[0]>per//24:
            last[0]=i; two=1. if (k>=nyk and nv>0 and c[i]>ny/nv and l[i]<=ny/nv+.3*A) else 0.
            out.append((6.,float(i),min(lo6,vw)-.3*A,dhi,zs,vr,ab/cn,two,(c[i]/dop-1)/(A/c[i]),tr,sv/(m*mv[i])))
        # 6б. VWAP Нью-Йорка
        if cnn>=per//24 and abn>=.8*cnn and nv>0 and l[i]<=ny/nv+.1*A and c[i]>ny/nv and c[i]>vw and i-last[1]>per//24:
            last[1]=i; out.append((6.5,float(i),min(lo6,ny/nv)-.3*A,dhi,zs,vr,abn/cnn,0.,(c[i]/dop-1)/(A/c[i]),tr,sv/(m*mv[i])))
        # 7. агресивний об'єм із результатом, вхід на його тесті
        if P_i>0 and i-P_i<=per//6:
            if c[i]<P_lo: P_i=-1
            elif i-P_i>=3 and l[i]<=P_lvl+.1*A and c[i]>P_lvl: out.append((7.,float(i),P_lo-.2*A,h[P_i:i+1].max(),P_d,P_v,zs,float(i-P_i),1. if c[i]>vw else 0.,tr,0.)); P_i=-1
        if z>=4 and vr>=3 and c[i]-o[i]>1.5*A and (c[i]-l[i])/(h[i]-l[i]+1e-300)>.7: P_i=i; P_lvl=tp; P_lo=l[i]; P_v=vr; P_d=z
        # 4. закол: зняли мінімум і повернулись, велика дельта продажів
        L=l[i-per//6:i].min()
        if l[i]<L and c[i]>L and vr>=2 and i-last[3]>6:
            last[3]=i; out.append((4.,float(i),l[i]-.15*A,h[i-per//6:i].max(),z,vr,(min(o[i],c[i])-l[i])/A,(L-l[i])/A,1. if c[i]>vw else 0.,tr,0.))
        # 8. боковий день: межі вчорашнього профілю, поглинання, зустрічний об'єм, злам
        if day<len(VA) and VA[day,0]==VA[day,0]:
            val,poc,vah,mn,mx=VA[day]; ins=val<=dop<=vah
            for li in range(2):
                X=val if li==0 else mn; e=l[i-8:i+1].min(); jm=i
                if not(e<=X+.05*A) or i-last[4+li]<=per//24: continue
                # продажі без результату: найбільша від'ємна дельта за 8 свічок, але закриття не нижче рівня
                zz=0.; 
                for j in range(i-8,i): 
                    x=(d[j]+d[j-1])/(2*md[i]); 
                    if x<zz: zz=x
                brk=c[i]>h[i-3:i].max() and c[i]>X
                if brk and c[i]>o[i]:
                    last[4+li]=i; out.append((8.+li*.5,float(i),e-.15*A,vah,-zz,z,1. if ins else 0.,vr,(poc-c[i])/A,tr,(c[i]-e)/A))
    return out
def profile(X,a):
    """Вчорашній профіль: 70% обсягу навколо POC, 60 цінових полиць."""
    D=N5//288; V=np.full((D+1,5),np.nan)
    for y in range(a//288+1,D):
        x=X[y*288:y*288+288]; lo,hi=x[:,2].min(),x[:,1].max()
        if not hi>lo or x[:,4].sum()<=0: continue
        b=np.clip(((x[:,1]+x[:,2]+x[:,3])/3-lo)/(hi-lo)*60,0,59).astype(int); p=np.bincount(b,x[:,4],60); k=int(p.argmax()); i=j=k; s=p[k]; T=.7*p.sum()
        while s<T:
            u=p[j+1] if j<59 else -1; w=p[i-1] if i>0 else -1
            if u>=w: j+=1; s+=u
            else: i-=1; s+=w
        st=(hi-lo)/60; V[y+1]=(lo+i*st,lo+(k+.5)*st,lo+(j+1)*st,lo,hi)
    return V
@nb.njit(cache=True,error_model='numpy')
def walk(O,H,L,C,e,sd,st,tg,pct,rr,hold,don):
    """Повертає результат (частка) для: стоп структури з тейками rr; ціль автора; стоп pct% з тейками 3R/без; ковзний."""
    p=C[e]; n=len(C); m=len(rr); out=np.full(m+4,np.nan)
    for q in range(m+4):
        s=st if q<=m else p*(1-sd*pct); R=sd*(p-s)/p
        if not R>0: continue
        T=rr[q]*R if q<m else (sd*(tg/p-1) if q==m else (3*R if q==m+1 else 1e9))
        if q==m and not T>.3*R: continue
        x=np.nan; S=s
        for j in range(e+1,min(e+hold+1,n)):
            lo=L[j] if sd>0 else H[j]; hi=H[j] if sd>0 else L[j]
            if sd*(lo-S)<=0: x=sd*((S if sd*(O[j]-S)>0 else O[j])/p-1); break
            if sd*(hi/p-1)>=T: x=max(T,sd*(O[j]/p-1)); break
            if q==m+3 and (j-e)%(don//20)==0 and j-don>=0:
                z=L[j-don+1:j+1].min() if sd>0 else H[j-don+1:j+1].max()
                if sd*(z-S)>0: S=z
        if x!=x: x=sd*(C[min(e+hold,n-1)]/p-1)
        out[q]=x
    return out
RR=np.array([1.,2.,3.,5.,99.]); COL='s i stop tg p1 p2 p3 p4 p5 tr p6'.split(); RC=['r1','r2','r3','r5','rt','rg','m3','mt','md']
NAME={1:'засаджені, від межі',1.5:'засаджені, на зламі',2:'ліквідація, одразу (ніж)',2.5:'ліквідація, після боковика',3:'проштовхування',4:'закол',5:'боковик за трендом',6:'VWAP дня за трендом',6.5:'VWAP Нью-Йорка',7:'тест агресивного об\'єму',8:'межа вчорашнього VA',8.5:'вчорашній мінімум/максимум'}
if __name__=='__main__':
    al=[]; z0=time.time()
    for ci,k in enumerate(T20):
        X,a=load(k); Y=X.copy(); Y[:,0]=1/X[:,0];Y[:,1]=1/X[:,2];Y[:,2]=1/X[:,1];Y[:,3]=1/X[:,3];Y[:,5]=-X[:,5]
        V=profile(X,a); VN=1/V[:,[2,1,0,4,3]]
        for sd,Z,W in((1,X,V),(-1,Y,VN)):
            for tf,q in((0,1),(1,3),(2,6),(3,12),(4,48)):
                s,(o,h,l,c,v,d,oi)=agg(Z,a,q); s0=s
                if sd<0: pass
                if tf<2: s=-(-a//288)*288; cut=(s-s0)//q; o,h,l,c,v,d,oi=(x[cut:] for x in(o,h,l,c,v,d,oi)); c1=1e6 if sd<0 else 0.; E=intra(o,h,l,c,v,d,s,288//q,W,1.,oi)
                else: E=swing(o,h,l,c,v,d,oi,1.)
                if not len(E): continue
                E=np.array(E); e5=s+(E[:,1].astype(int)+1)*q-1; hold=288 if tf==0 else 576 if tf==1 else q*100; pct=.01 if tf<2 else .02 if tf<4 else .025
                R=np.array([walk(X[:,0],X[:,1],X[:,2],X[:,3],e,sd,st if sd>0 else 1/st,(tg if sd>0 else 1/tg) if tg else 0.,pct,RR,hold,q*20) for e,st,tg in zip(e5,E[:,2],E[:,3])]); f=pd.DataFrame(E,columns=COL); f[RC]=R; f['e']=e5; f['sd']=sd; f['tf']=tf; f['coin']=ci; f['risk']=np.abs(E[:,2]/(X[e5,3] if sd>0 else 1/X[e5,3])-1); f['pct']=pct; al.append(f)
        print(k,sum(map(len,al)),round(time.time()-z0),flush=True)
    pd.concat(al).to_parquet('ev6.parquet')
