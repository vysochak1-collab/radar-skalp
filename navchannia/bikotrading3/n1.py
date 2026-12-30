"""Нові правила з відео: убер-блоки, накопичення після ліквідації, засаджені через VWAP, виснаження тренду, об'єм на POC."""
import sys; sys.path[:0]=['/home/claude/scalp/ai/v6']
from str import *
@nb.njit(cache=True,error_model='numpy')
def poc(h,l,c,v,W,step):
    """POC ковзного вікна W свічок, оновлення кожні step."""
    n=len(c); P=np.full(n,np.nan); cur=np.nan
    for i in range(W,n):
        if (i-W)%step==0:
            lo=l[i-W:i].min(); hi=h[i-W:i].max(); 
            if hi>lo:
                b=np.zeros(80)
                for j in range(i-W,i): b[min(79,int(((h[j]+l[j]+c[j])/3-lo)/(hi-lo)*80))]+=v[j]
                cur=lo+(np.argmax(b)+.5)*(hi-lo)/80
        P[i]=cur
    return P
@nb.njit(cache=True,error_model='numpy')
def nov(o,h,l,c,v,d,q,P,tf):
    a,mv,md,ema=base(h,l,c,v,d); n=len(c); out=[(0.,)*11]; out.pop(); last=np.full(10,-999)
    B_i=-1;B_h=0.;B_l=0.;B_v=0.;B_out=0;B_vr=0.;B_d=0.;B_top=0.
    L_i=-1;L_lo=0.;L_g=0.;L_r=0.;L_brk=0;L_hh=0.
    X_i=-1;X_hi=0.;X_lo=0.;X_g=0.;X_r=0.;X_z=0.
    for i in range(260,n):
        A=a[i]
        if not A>0 or not mv[i]>0 or not md[i]>0: continue
        tr=c[i]/ema[i]-1; vr=v[i]/mv[i]; z=d[i]/md[i]
        # 20 убер-блок: аномальний об'єм у вузькому діапазоні, вихід угору за трендом, ретест
        if B_i>0:
            if c[i]<B_l or i-B_i>60: B_i=-1
            else:
                B_top=max(B_top,h[i])
                if B_out==0 and c[i]>B_h+.5*A: B_out=1
                elif B_out>=1 and l[i]<=B_h and c[i]>=B_v and c[i]>o[i]:
                    out.append((20.,float(i),B_l-.1*A,B_top,B_vr,B_d,float(i-B_i),(B_top-B_h)/A,vr,tr,z)); B_out+=1
                    if B_out>2: B_i=-1
        if vr>=5 and (h[i]-l[i])<=2.2*A and c[i]>ema[i] and ema[i]>ema[i-20] and B_i<0: B_i=i;B_h=h[i];B_l=l[i];B_v=(h[i]+l[i]+c[i])/3;B_out=0;B_vr=vr;B_d=z;B_top=h[i]
        # 21 після ліквідації вниз: накопичення, вихід, ретест
        if L_i>0:
            if l[i]<L_lo or i-L_i>90: L_i=-1
            else:
                if L_brk==0:
                    if i-L_i>=8:
                        hh=h[L_i+3:i].max()
                        if c[i]>hh and c[i]-L_lo<8*A: L_brk=i; L_hh=hh
                elif l[i]<=L_hh+.1*A and c[i]>L_hh-.3*A and i>L_brk: out.append((21.,float(i),max(L_lo,L_hh-3*A)-.1*A,0.,L_g,L_r,float(L_brk-L_i),float(i-L_brk),vr,tr,z)); L_i=-1
        for m in(1,2,3):
            if not q[i]>0 or not q[i-m]>0: break
            g=q[i]/q[i-m]-1; r=c[i]/c[i-m]-1
            if g<=-.03 and r<-2.5*a[i-m]/c[i-m] and v[i-m+1:i+1].sum()/m>=2.5*mv[i-m+1] and d[i-m+1:i+1].sum()/m<-2*md[i-m+1]: L_i=i;L_lo=l[i-m+1:i+1].min();L_g=g;L_r=r;L_brk=0; break
        # 22 засаджені продавці: OI виріс унизу боковика, ціна вище VWAP від початку боковика, ретест VWAP
        w=24
        if q[i]>0 and q[i-w]>0 and i-last[0]>12:
            lo=l[i-w:i+1].min(); hi=h[i-w:i+1].max(); g=q[i]/q[i-w]-1
            if g>=.03 and (hi-lo)<6*A:
                pv=0.;vv=0.;up=0.;dn=0.;mid=(hi+lo)/2
                for j in range(i-w,i+1):
                    pv+=(h[j]+l[j]+c[j])/3*v[j];vv+=v[j]; x=q[j]-q[j-1]
                    if x>0:
                        if c[j]>mid: up+=x
                        else: dn+=x
                vw=pv/vv; il=np.argmin(l[i-w:i+1]); 
                if dn>.6*(up+dn) and l[i]<=vw+.1*A and c[i]>vw and c[i]>o[i] and h[i-6:i].max()>vw+.5*A and il<w-4: last[0]=i; out.append((22.,float(i),min(l[i-6:i+1].min(),vw-A)-.1*A,hi,g,dn/(up+dn),float(w-il),(hi-lo)/A,vr,tr,z))
        # 23 виснаження падіння → LONG: велике падіння, на новому мінімумі OI падає, дельта −, далі закриття над свічкою
        if X_i>0:
            if l[i]<X_lo or i-X_i>24: X_i=-1
            elif c[i]>X_hi: out.append((23.,float(i),X_lo-.1*A,0.,X_g,X_r,X_z,float(i-X_i),vr,tr,z)); X_i=-1
        W=180
        if q[i]>0 and q[i-2]>0:
            R=c[i]/c[i-W]-1; g=q[i]/q[i-2]-1
            if R<-10*A/c[i] and l[i]<=l[i-W:i].min() and g<=-.02 and z<=-3: X_i=i;X_hi=h[i];X_lo=l[i];X_g=g;X_r=R;X_z=z
        # 24 аномальний об'єм на POC великого профілю, закриття над ним
        if P[i]==P[i] and vr>=6 and l[i]<=P[i]+.3*A and h[i]>=P[i]-.3*A and c[i]>(h[i]+l[i])/2+.2*(h[i]-l[i]) and i-last[1]>6: last[1]=i; out.append((24.,float(i),l[i]-.15*A,h[i-24:i+1].max(),vr,z,(c[i]-P[i])/A,(h[i]-l[i])/A,0.,tr,z))
        # 25 каскад рівнів: ≥3 майже рівні вершини, підтискання (мінімуми ростуть), вхід ДО пробою
        if i-last[2]>12:
            H=h[i-48:i+1].max(); k=0; j=i-48; 
            while j<=i:
                if h[j]>=H-.35*A: k+=1; j+=4
                else: j+=1
            if k>=3 and c[i]>H-1.2*A and l[i-12:i+1].min()>l[i-24:i-12].min()>l[i-36:i-24].min() and c[i]>ema[i]: last[2]=i; out.append((25.,float(i),l[i-6:i+1].min()-.1*A,0.,float(k),(H-c[i])/A,vr,z,0.,tr,z))
    return out
NAME.update({20:'убер-блок, ретест',21:'накопичення після ліквідації, ретест',22:'засаджені, ретест VWAP',23:'виснаження тренду',24:'об\'єм на POC',25:'каскад рівнів, підтискання'})
if __name__=='__main__':
    al=[]; z0=time.time()
    for ci,k in enumerate(T20):
        X,a=load(k); Y=X.copy(); Y[:,0]=1/X[:,0];Y[:,1]=1/X[:,2];Y[:,2]=1/X[:,1];Y[:,3]=1/X[:,3];Y[:,5]=-X[:,5]
        for sd,Z in((1,X),(-1,Y)):
            for tf,q in((0,1),(1,3),(3,12),(4,48)):
                s,(o,h,l,c,v,d,oi)=agg(Z,a,q); W={0:2880,1:960,3:240,4:180}[tf]; E=nov(o,h,l,c,v,d,oi,poc(h,l,c,v,W,max(1,W//20)),tf)
                if not len(E): continue
                E=np.array(E); e5=s+(E[:,1].astype(int)+1)*q-1; hold={0:288,1:576,3:1200,4:4800}[tf]; pct=.01 if tf<2 else .02 if tf<4 else .025
                R=np.array([walk(X[:,0],X[:,1],X[:,2],X[:,3],e,sd,st if sd>0 else 1/st,(tg if sd>0 else 1/tg) if tg else 0.,pct,RR,hold,q*20) for e,st,tg in zip(e5,E[:,2],E[:,3])]); f=pd.DataFrame(E,columns=COL); f[RC]=R; f['e']=e5; f['sd']=sd; f['tf']=tf; f['coin']=ci; f['risk']=np.abs(E[:,2]/(X[e5,3] if sd>0 else 1/X[e5,3])-1); f['pct']=pct; al.append(f)
        print(k,sum(map(len,al)),round(time.time()-z0),flush=True)
    pd.concat(al).to_parquet('evn.parquet')
