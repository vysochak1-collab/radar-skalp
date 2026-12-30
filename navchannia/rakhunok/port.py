from sim import *
import pandas as pd
sys.path.insert(0,'/home/claude/scalp/ai/v3')
def regime():     # 0 бик біля піка,1 відкат,2 невизн.,3 ведмідь,4 глибокий — за BTC, без майбутнього
    from f4 import Day; X=np.stack([P[0][:len(S)*12].reshape(-1,12,4)[:,0,0],P[0][:len(S)*12].reshape(-1,12,4)[:,:,1].max(1),P[0][:len(S)*12].reshape(-1,12,4)[:,:,2].min(1),P[0][:len(S)*12].reshape(-1,12,4)[:,-1,3]],1); d=Day(X,0); c=X[:,3]; top=np.fmax(d.h365[d.di],c); x=1-c/top; m=d.m200[d.di]; r=np.where(c>=m,np.where(x<.1,0,1),np.where(x>.5,4,np.where(x>.2,3,2))); r[np.isnan(m)]=2; return r.astype(np.int64)
import os
if not os.path.exists('reg.npy'): np.save('reg.npy',regime())
REG=np.load('reg.npy')
K=('slots','risk','stop','flip','hold','add','addsz','addw','lpos','ltot','lnet','ddstart','ddfull','daycap','rot','coolh','strong','pull','losscap')
D0=dict(slots=5,risk=.01,stop=3.,flip=-2.,hold=48,add=0.,addsz=0.,addw=48,lpos=3.,ltot=6.,lnet=99.,ddstart=1.,ddfull=2.,daycap=9.,rot=0.,coolh=0,strong=0.,pull=0.,losscap=9.)
@nb.njit(cache=True)
def book(P,F,S,G,REG,TH,FEE,slip,h0,h1,a,rm,sidem,ok):
    slots=int(a[0]);risk,stop,flip,hold,add,addsz,addw,lpos,ltot,lnet,dds,ddf,dayc,rot,cool,strong,pull,lossc=a[1:]
    nc=P.shape[0]; eq=1.; peak=1.; E=np.ones(h1-h0); qty=np.zeros(nc);ent=np.zeros(nc);sd=np.zeros(nc);st=np.zeros(nc);t0=np.zeros(nc,np.int64);g0=np.zeros(nc);addp=np.zeros(nc);addq=np.zeros(nc);rk=np.zeros(nc);pn=np.zeros(nc);ref=np.zeros(nc); last=np.full(nc,-10**9); exp=np.zeros(h1-h0); T=[]; dayeq=1.; scr=np.zeros(nc); mon=1.
    for h in range(h0,h1):
        if h%24==0: dayeq=eq
        # шлях години h (свічки h*12..h*12+11) для відкритих
        for c in range(nc):
            if qty[c]==0: continue
            for j in range(h*12,h*12+12):
                s=sd[c]; lo=P[c,j,2 if s>0 else 1]
                if addq[c]>0 and s*(lo-addp[c])<=0 and h-t0[c]<=addw/1:
                    q=addq[c]; ent[c]=(ent[c]*qty[c]+addp[c]*q)/(qty[c]+q); qty[c]+=q; cost=q*addp[c]*(slip*.3+FEE[c]); eq-=cost; pn[c]-=cost; addq[c]=0
                if s*(lo-st[c])<=0:
                    px=st[c] if s*(P[c,j,0]-st[c])>0 else P[c,j,0]; r=s*(px-ent[c])*qty[c]-qty[c]*px*(slip/2+FEE[c]); eq+=r; pn[c]+=r; T.append((h,c,s,pn[c],rk[c],h-t0[c],1.,ref[c])); qty[c]=0; addq[c]=0; last[c]=h; break
            if qty[c]>0: f=sd[c]*F[c,h]*qty[c]*P[c,h*12+11,3]; eq-=f; pn[c]-=f
        # вихід за ШІ або за часом
        for c in range(nc):
            if qty[c]==0: continue
            z=S[h,c]; s=sd[c]; out=0.
            if z==z and s*z<flip: out=4.
            elif h-t0[c]>=hold: out=2. if not(z==z and s*z>=TH[h]) else 0.
            if out>0: px=P[c,h*12+11,3]; r=s*(px-ent[c])*qty[c]-qty[c]*px*(slip/2+FEE[c]); eq+=r; pn[c]+=r; T.append((h,c,s,pn[c],rk[c],h-t0[c],out,ref[c])); qty[c]=0; addq[c]=0; last[c]=h
        fl=0.;tot=0.;net=0.;n=0
        for c in range(nc):
            if qty[c]>0: m=P[c,h*12+11,3]; fl+=sd[c]*(m-ent[c])*qty[c]; tot+=m*qty[c]; net+=sd[c]*m*qty[c]; n+=1
        V=eq+fl; peak=max(peak,V); E[h-h0]=V; exp[h-h0]=tot/V if V>0 else 0
        if V<=.05: E[h-h0:]=max(V,0); break
        # гальмо просадки
        dd=1-V/peak; k=1. if dd<=dds else max(.25,1-.75*(dd-dds)/(ddf-dds+1e-9))
        if V/dayeq-1<-dayc: continue
        for _ in range(slots):
            b=-1;bz=0.
            for c in range(nc):
                if qty[c]>0 or not ok[c]: continue
                z=S[h,c]
                if z==z and abs(z)>=TH[h] and abs(z)>bz and h-last[c]>=cool and P[c,h*12+11,3]==P[c,h*12+11,3]: bz=abs(z);b=c
            if b<0: break
            if n>=slots:
                if rot<=0: break
                w=-1;wz=1e9
                for c in range(nc):
                    if qty[c]>0: z=S[h,c]*sd[c]; z=z if z==z else 0.; 
                    if qty[c]>0 and z<wz: wz=z;w=c
                if bz-wz<rot: break
                c=w; px=P[c,h*12+11,3]; r=sd[c]*(px-ent[c])*qty[c]-qty[c]*px*(slip/2+FEE[c]); eq+=r; pn[c]+=r; T.append((h,c,sd[c],pn[c],rk[c],h-t0[c],5.,ref[c])); tot-=px*qty[c]; net-=sd[c]*px*qty[c]; qty[c]=0; addq[c]=0; last[c]=h; n-=1
            c=b; s=1. if S[h,c]>0 else -1.; px=P[c,h*12+11,3]; g=G[h,c]; dist=stop*g
            R=risk*k*rm[REG[h]]*(sidem[0] if s>0 else sidem[1])*(1+strong*min(1.,(bz/TH[h]-1)/.5))*V
            N=min(R/dist,lpos*V,max(0.,ltot*V-tot)); 
            room=lnet*V-s*net; N=min(N,max(0.,room))
            if N<.02*V*min(1.,risk*10): last[c]=h if False else last[c]; break
            qf=1/(1+addsz) if add>0 else 1.
            q=N*qf/px; qty[c]=q; ent[c]=px; sd[c]=s; st[c]=px*(1-s*dist); t0[c]=h; g0[c]=g; cost=q*px*(slip/2+FEE[c]); eq-=cost; pn[c]=-cost; rk[c]=N*dist; ref[c]=V; tot+=N; net+=s*N; n+=1
            addq[c]=N*(1-qf)/px if add>0 else 0.; addp[c]=px*(1-s*add*g)
    return E,exp,T
def sim(q=.95,h0=None,h1=None,rm=(1,1,1,1,1),side=(1,1),coins=None,Sx=None,**k):
    a={**D0,**k}; h0=h0 or YH[2023]; h1=h1 or min(len(S),YH[2027])-2; ok=np.ones(20,bool) if coins is None else np.isin(np.arange(20),coins)
    E,x,T=book(P,F,(S if Sx is None else Sx).astype('f8'),G.astype('f8'),REG,TH[q],FEE,SLIP,h0,h1,np.array([float(a[x]) for x in K]),np.array(rm,float),np.array(side,float),ok); return E,x,np.array(T),h0
def stat(E):
    yr=len(E)/8766; w=E[::168]; r=np.diff(np.log(np.maximum(w,1e-6))); dd=(1-E/np.maximum.accumulate(E)).max(); return (E[-1]/E[0])**(1/yr)-1,dd,r.mean()/(r.std()+1e-12)*52**.5
def line(tag,R):
    E,x,T,h0=R; k=YH[2025]-h0; o=[]
    for n,e in(('23–24',E[:k]),('25–26',E[k:])):
        if len(e)<500: continue
        c,d,s=stat(e); o.append(f'{n}: {100*c:+.0f}%/рік, просадка {100*d:.0f}%, Шарп {s:.2f}')
    t=T[:,3]/T[:,7]; print(f'{tag:44s}',' | '.join(o),f'| угод {len(T)}, плече сер. {x.mean():.1f}',flush=True)
