import numpy as np,numba as nb,glob,os,sys,pandas as pd
HZ=np.array([10,60,300,1800,7200])
@nb.njit(cache=True)
def ev(x,K,AGE,DIN):
    """Події стакана. side +1 — підтримка (bid), −1 — опір (ask). Повертає рядки."""
    n=len(x); out=[(0.,)*22]; out.pop(); last=np.full((8,2),-9999)
    bid=x[:,5];ask=x[:,6]; mid=(bid+ask)/2
    brk_p=np.zeros(2);brk_t=np.full(2,-1)
    mvp=np.zeros((2,8));mvt=np.full((2,8),-9999);mvn=np.zeros(2,np.int64)
    for i in range(900,n-1):
        for s in range(2):
            sg=1. if s==0 else -1.; b=bid[i] if s==0 else ask[i]; md=x[i,19+s]
            if not md>0: continue
            typ=0; pw=0.;w=0.;ag=0.
            # 1: відбиття від сайзу
            for j in range(3):
                p=x[i,23+s*9+j*3]; z=x[i,24+s*9+j*3]; a=x[i,25+s*9+j*3]
                if p<=0 or z<K*md or a<AGE: continue
                d=sg*(b-p)/p
                if 0<=d<=DIN:
                    far=0
                    for q in range(i-600,i,20):
                        bb=bid[q] if s==0 else ask[q]
                        if sg*(bb-p)/p>=.002: far=1; break
                    if far and i-last[1,s]>300: typ=1;pw=p;w=z;ag=a; break
            # 2: айсберг: по рівню проторгували значно більше, ніж видно
            if typ==0:
                e=x[i,41+s]; dsp=x[i,43] if s==0 else x[i,11]*0+md
                if e>=8*md and e>=K*md and i-last[2,s]>300 and (bid[i-20:i+1].min()==b if s==0 else ask[i-20:i+1].max()==b): typ=2;pw=b;w=e;ag=20.
            # 3: переставляш: найбільша лімітка тричі пересунулась за ціною
            if typ==0:
                p=x[i,23+s*9]; z=x[i,24+s*9]; p0=x[i-1,23+s*9]; z0=x[i-1,24+s*9]
                if p>0 and p0>0 and p!=p0 and abs(z/z0-1)<.1 and z>=K*md and sg*(p/p0-1)>0 and abs(p/p0-1)<.004:
                    mvn[s]+=1; mvt[s,mvn[s]%8]=i
                    if i-mvt[s,(mvn[s]-2)%8]<600 and i-last[3,s]>600: typ=3;pw=p;w=z;ag=0.
            # 4: стіну з'їли (пробиття великої лімітки) → рух далі, бік протилежний
            if typ==0:
                p=x[i-5,23+s*9]; z=x[i-5,24+s*9]; a=x[i-5,25+s*9]
                if p>0 and z>=K*md and a>=AGE and sg*(b-p)/p<0 and sg*((bid[i-5] if s==0 else ask[i-5])-p)/p>=0 and i-last[4,s]>300: typ=4;pw=p;w=z;ag=a
            # 5: контроль: ціна на мінімумі 10 хв без великої лімітки поруч
            if typ==0 and i%7==0:
                ext=(bid[i-600:i].min()>=b) if s==0 else (ask[i-600:i].max()<=b)
                near=False
                for j in range(3):
                    p=x[i,23+s*9+j*3]
                    if p>0 and x[i,24+s*9+j*3]>=K*md/2 and abs(b/p-1)<.002: near=True
                if ext and not near and i-last[5,s]>600: typ=5;pw=b;w=0.;ag=0.
            if typ==0: continue
            last[typ,s]=i; sd=sg if typ!=4 else -sg; m0=mid[i]; f=[0.]*5
            for h in range(5): f[h]=sd*(mid[min(i+HZ[h],n-1)]/m0-1)*1e4
            im=(x[i,12]-x[i,16])/(x[i,12]+x[i,16]+1e-9)*sd; im1=(x[i,14]-x[i,18])/(x[i,14]+x[i,18]+1e-9)*sd
            vol=np.abs(np.diff(np.log(mid[i-900:i+1:60]))).mean()*1e4; dl=0.;vv=0.
            for q in range(i-60,i+1): dl+=x[q,7]-x[q,8]; vv+=x[q,7]+x[q,8]
            # угода за ринком: стоп за стіною, тейки 0.3 / 0.6 / 1.2 %, до 2 год; ціна входу ask/bid
            en=ask[i] if sd>0 else bid[i]; st=pw*(1-sd*.0005) if typ in(1,2) else en*(1-sd*.003); R=sd*(en-st)/en; r=[np.nan]*3
            if R>.0002:
                for t in range(3):
                    T=(.003,.006,.012)[t]; y=np.nan
                    for q in range(i+1,min(i+7200,n)):
                        lo=x[q,1] if sd>0 else x[q,4]; hi=x[q,2] if sd>0 else x[q,3]
                        if sd*(lo-st)<=0: y=sd*(min(st,lo)/en-1) if sd>0 else sd*(max(st,lo)/en-1); break
                        if sd*(hi/en-1)>=T: y=T; break
                    if y!=y: y=sd*((bid[min(i+7200,n-1)] if sd>0 else ask[min(i+7200,n-1)])/en-1)
                    r[t]=y*1e4
            out.append((float(typ),float(i),sd,w/md,w,ag,(ask[i]-bid[i])/m0*1e4,im,im1,vol,dl/(vv+1e-9)*sd,R*1e4,f[0],f[1],f[2],f[3],f[4],r[0],r[1],r[2],x[i,7]+x[i,8],sg*(b-pw)/pw*1e4))
    return out
CC='typ i sd k usd age spr im im1 vol dl R f10 f60 f300 f1800 f7200 t3 t6 t12 q dist'.split()
if __name__=='__main__':
    A=[]
    for fn in sorted(glob.glob('out/*.npz')):
        try: x=np.load(fn)['x'].astype('f8')
        except Exception: continue
        c,d=os.path.basename(fn)[:-4].split('_'); E=ev(x,15.,60.,.0006)
        if len(E): y=pd.DataFrame(E,columns=CC); y['c']=c; y['d']=d; A.append(y)
    a=pd.concat(A); a.to_parquet('w1.parquet'); a['y']=a.d.str[:4]; print('днів×монет',len(A),'подій',len(a))
    N={1:'відбиття від лімітки ≥15×',2:'айсберг',3:'переставляш',4:'лімітку з\'їли, рух далі',5:'контроль: мінімум без лімітки'}
    for t in N:
        z=a[a.typ==t]; 
        if len(z)<30: continue
        g=z.groupby(['c','d']).agg({k:'mean' for k in('f10','f60','f300','f1800','f7200','t3','t6','t12')}); se=lambda k:z[k].mean()/(z[k].std()/np.sqrt(len(g)*max(1,len(z)/len(g))**.5))
        print(f'{N[t]:34s} n{len(z):6d} спред {z.spr.median():.1f} стоп {z.R.median():.0f} б.п. | рух б.п.:',' '.join(f'{k[1:]}с {z[k].mean():+.1f}(t{se(k):+.1f})' for k in('f10','f60','f300','f1800','f7200')),'| угоди б.п.:',' '.join(f'{q}% {z[k].mean():+.1f}' for k,q in(('t3','0.3'),('t6','0.6'),('t12','1.2'))),'| плюсових',f'{(z.t6>0).mean():.0%}')
