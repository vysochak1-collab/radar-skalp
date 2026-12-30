"""Система Bikotrading у коді: ключовий рівень (екстремуми тіней), пробій і хибний пробій (1 бар, 2 бари, складний), свічки, великий обсяг, ретест, дивергенція обсягу."""
import sys; sys.path[:0]=['/home/claude/scalp/ai/rr','/home/claude/scalp/ai/v3','/home/claude/scalp/ai/v2','/home/claude/scalp/ai']
import numpy as np,numba as nb,pandas as pd,time
K5='/home/claude/scalp/k5/'; T20='BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT 1000PEPE SUI ENA ARB FET ZEC TAO NEAR WLD'.split(); N5=628992; T0=1609459200000
COL='type nb touch volr star engulf hang doji piv trend approach tvol div age stop atr i sd'.split()   # type: 0 хибний пробій, 1 пробій, 2 лише свічка на екстремумі, 3 ретест
@nb.njit(cache=True)
def scan(o,h,l,c,v,sd):
    """Ведмежа версія: рівень опору. sd лише записується. Бичача — на перевернутих цінах."""
    n=len(c); W=200; k=5; out=[]; a=np.zeros(n); a[0]=h[0]-l[0]; mv=np.zeros(n); s=0.
    for i in range(1,n): a[i]=a[i-1]+(max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))-a[i-1])/14
    for i in range(n):
        mv[i]=s/20 if i>=20 else np.nan
        s+=v[i]; 
        if i>=20: s-=v[i-20]
    vr=v/np.where(mv>0,mv,np.nan)
    P=[0]; P.pop(); FB=[0]; FB.pop(); LO=[0.]; LO.pop()   # опорні верхи: номер, перша свічка із закриттям вище, мінімум після них
    for i in range(k,n):
        j=i-k; top=j>=k
        if top:
            for g in range(1,k+1):
                if h[j-g]>h[j] or h[j+g]>=h[j]: top=False; break
        if top:
            m=l[j+1]
            for g in range(j+1,i): m=min(m,l[g])
            P.append(j); FB.append(0); LO.append(m)
        while len(P) and P[0]<i-W: P.pop(0); FB.pop(0); LO.pop(0)
        if i<60 or not a[i]>0: 
            for q in range(len(P)):
                if FB[q]==0 and c[i]>h[P[q]]: FB[q]=i
                LO[q]=min(LO[q],l[i])
            continue
        A=a[i-1]; b=abs(c[i]-o[i]); r=h[i]-l[i]+1e-300; up=h[i]-max(o[i],c[i]); lo=min(o[i],c[i])-l[i]
        # свічки: падаюча зірка, ведмеже поглинання, повішений, доджі — на поточній або попередній свічці
        star=eng=hang=doj=0
        for q in(i,i-1):
            bq=abs(c[q]-o[q]); rq=h[q]-l[q]+1e-300; uq=h[q]-max(o[q],c[q]); lq=min(o[q],c[q])-l[q]
            if uq>=2*bq and lq<=.25*rq and rq>.8*A: star=1
            if lq>=2*bq and uq<=.15*rq and rq>.8*A: hang=1
            if bq<.1*rq and rq>.6*A: doj=1
            if c[q]<o[q] and c[q-1]>o[q-1] and c[q]<=o[q-1] and o[q]>=c[q-1]-.05*A and bq>.5*A: eng=1
        tr=(max(h[i],h[i-1])-min(l[i-10:i+1].min(),l[i-20:i-9].min()))/A
        hh=h[i-20:i-1].max(); ext=max(h[i],h[i-1])>=hh
        vs=0.
        for q in range(i-7,i+1):
            if vr[q]>vs: vs=vr[q]
        dv=0.
        s1=v[i-9:i+1].mean(); s2=v[i-39:i-9].mean(); dv=s1/(s2+1e-300)
        # лише свічка на локальному верху
        if ext and tr>3 and (star or eng or hang or doj): out.append((2.,0.,0.,vs,float(star),float(eng),float(hang),float(doj),0.,tr,0.,0.,dv,0.,max(h[i],h[i-1])+.1*A,A,float(i),sd))
        bt=-1; bb=(0.,0.,0.,0.,0.,0.,0.,0.); et=-1; eb=bb; rt=-1; rb=bb
        for q in range(len(P)):
            p=P[q]; L=h[p]
            if p>i-10 or L-LO[q]<2*A: continue
            fb=FB[q]
            fresh=fb==0 and h[i]>L
            back=fb>0 and i-fb<=6 and fb<i and c[i]<L
            ret=fb>0 and i-fb>6 and i-fb<=60
            if not(fresh or back or ret): continue
            t=0; tv=0.
            for z in range(len(P)):
                if h[P[z]]<=L+1e-12 and h[P[z]]>=L-.3*A and P[z]<=i-k:
                    t+=1; 
                    if vr[P[z]]>tv: tv=vr[P[z]]
            if (fresh and c[i]<L) or back:   # хибний пробій
                f=i if fresh else fb; nbk=i-f; ex=h[f:i+1].max(); mvv=0.
                for z in range(f,i+1):
                    if vr[z]>mvv: mvv=vr[z]
                ok=True
                for z in range(f,i):
                    if c[z]<L: ok=False
                if ok and t>bt: bt=t; bb=(float(nbk),float(t),mvv,L,ex,tv,float(i-p),0.)
            elif fresh and c[i]>L:           # справжній пробій угору — сигнал у бік пробою
                ap=(h[i-5:i]-l[i-5:i]).mean()/A
                near=(L-c[i-1])/A
                if t>et: et=t; eb=(ap,float(t),vr[i],L,near,tv,float(i-p),l[i-5:i+1].min())
            elif ret and h[i-1]>L and l[i]<=L+.1*A and c[i]>L and c[i]>o[i]:   # ретест зверху: рівень став підтримкою
                bad=False
                for z in range(fb+1,i):
                    if l[z]<=L+.1*A: bad=True; break
                if not bad and t>rt: rt=t; rb=(0.,float(t),vr[i],L,0.,tv,float(i-p),min(l[i],l[i-1]))
        if bt>0: out.append((0.,bb[0],bb[1],bb[2],float(star),float(eng),float(hang),float(doj),bb[3],tr,0.,bb[5],dv,bb[6],bb[4]+.1*A,A,float(i),sd))
        if et>0: out.append((1.,0.,eb[1],eb[2],0.,0.,0.,0.,eb[3],eb[4],eb[0],eb[5],dv,eb[6],eb[7]-.1*A,A,float(i),-sd))
        if rt>0: out.append((3.,0.,rb[1],rb[2],0.,0.,0.,0.,rb[3],tr,0.,rb[5],dv,rb[6],rb[7]-.1*A,A,float(i),-sd))
        for q in range(len(P)):
            if FB[q]==0 and c[i]>h[P[q]]: FB[q]=i
            LO[q]=min(LO[q],l[i])
    return out
@nb.njit(cache=True)
def walk(O,H,L,C,e,sd,st,rr,hold):
    """Від закриття 5-хв свічки e. Повертає рух у наш бік (частка) для кожного тейка rr (у стопах), стоп перший, якщо в одній свічці обидва."""
    p=C[e]; R=sd*(p-st)/p; m=len(rr); out=np.full(m+2,np.nan); 
    if not R>0: return out
    n=len(C); left=m; done=np.zeros(m,np.bool_)
    for j in range(e+1,min(e+hold+1,n)):
        lo=L[j] if sd>0 else H[j]; hi=H[j] if sd>0 else L[j]; op=O[j]
        if sd*(lo-st)<=0:
            x=sd*((st if sd*(op-st)>0 else op)/p-1)
            for q in range(m):
                if not done[q]: out[q]=x
            left=0; done[:]=True; break
        g=sd*(hi/p-1)
        for q in range(m):
            if not done[q] and g>=rr[q]*R: out[q]=max(rr[q]*R,sd*(op/p-1)); done[q]=True; left-=1
        if left==0: break
    if left>0:
        z=min(e+hold,n-1); x=sd*(C[z]/p-1)
        for q in range(m):
            if not done[q]: out[q]=x
    out[m]=sd*(C[min(e+48,n-1)]/p-1); out[m+1]=sd*(C[min(e+288,n-1)]/p-1); return out
def load(k):
    x=np.load(K5+k+'.npy'); t=((x[:,0]-T0)//300000).astype(int); m=(t>=0)&(t<N5); X=np.full((N5,5),np.nan); X[t[m]]=x[m][:,1:6]; f=pd.Series(X[:,3]).ffill().values; z=np.isnan(X[:,3]); X[z,:4]=f[z][:,None]; X[z,4]=0; a=int(np.argmax(~np.isnan(f))); return X,a
RR=np.array([1.,2.,3.,5.,99.]); TF={'15 хв':3,'30 хв':6,'1 год':12,'4 год':48,'1 день':288}
if __name__=='__main__':
    al=[]; z0=time.time()
    for ci,k in enumerate(T20):
        X,a=load(k)
        for tn,(tfn,q) in enumerate(TF.items()):
            s=-(-a//q)*q; n=(N5-s)//q; w=X[s:s+n*q].reshape(n,q,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1)
            E=scan(o,h,l,c,v,-1.)+[(*e[:8],-e[8],*e[9:14],-e[14],*e[15:]) for e in scan(-o,-l,-h,-c,v,1.)]
            E=np.array(E); e5=s+(E[:,16].astype(int)+1)*q-1; R=np.array([walk(X[:,0],X[:,1],X[:,2],X[:,3],e,d,st,RR,q*(100 if q<288 else 30)) for e,d,st in zip(e5,E[:,17],E[:,14])])
            d=pd.DataFrame(E,columns=COL); d['e']=e5; d['coin']=ci; d['tf']=tn; d['risk']=np.abs(X[e5,3]-E[:,14])/X[e5,3]
            for i_,r in enumerate(['r1','r2','r3','r5','rt','h4','h24']): d[r]=R[:,i_]
            al.append(d.astype('f4').assign(e=e5))
        print(k,sum(map(len,al)),round(time.time()-z0),flush=True)
    pd.concat(al).to_parquet('ev.parquet')
