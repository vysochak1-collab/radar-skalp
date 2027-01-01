"""Спільний рахунок із трьох джерел: 0 — ШІ, 1 — пробої, 2 — суддя входу."""
import sys,io,contextlib; sys.path[:0]=['/home/claude/scalp/ai/v8','/home/claude/scalp/ai/v7','/home/claude/scalp/ai/v6','/home/claude/scalp/ai/v5']
with contextlib.redirect_stdout(io.StringIO()):
    from r3c import *
U=un(R4,mk(P2,'six'))
import os
PEN=float(os.environ.get('PEN','0'))
@nb.njit
def fill(P,c,h,s,p,off,wait,mkt):
    if off<=0: return p,0
    l=p*(1+(-s)*off); a=(h+1)*12+3; b=min(a+int(wait*12),P.shape[1])
    for j in range(a,b):
        if s*((P[c,j,2] if s>0 else P[c,j,1])*(1+s*PEN)-l)<=0: return l,j
    return (P[c,b-1,3],b) if mkt==1 else (-1.,0)
@nb.njit
def joint(P,W,CL,Sx,Se,G,TH,FEE,slip,ev,jv,h0,h1,ra,rb,rc,slA,slB,same,slC,sameC,net,rest,takeB,takeC,hold,late,cap,minrr,blk,tot,order,z_):
    flip,conf,beA,lkA,trA,beC,lkC,trC,perh,limA,limC,wait,mkt,minhold=z_; nc=20; M=3*nc; best=np.zeros(M); fb=np.zeros(M,np.int64); neg=np.zeros(M); rk=np.zeros(M); eq=1.; E=np.ones(h1-h0); X=np.zeros(h1-h0); qty=np.zeros(M);ent=np.zeros(M);sd=np.zeros(M);st=np.zeros(M);tk=np.zeros(M);t0=np.zeros(M,np.int64);pn=np.zeros(M);ref=np.zeros(M);ix=np.zeros(M); T=[(0.,)*11]; T.pop(); k0=0; q0=0; used=np.zeros(len(ev),np.bool_)
    for h in range(h0,h1):
        for m in range(M):
            if qty[m]==0: continue
            c=m%nc; s=sd[m]; px=np.nan; why=0.
            for j in range(h*12,h*12+12):
                if j<fb[m]: continue
                lo=P[c,j,2 if s>0 else 1]; hi=P[c,j,1 if s>0 else 2]
                if s*(lo-st[m])<=0: px=st[m] if s*(P[c,j,0]-st[m])>0 else P[c,j,0]; why=1.; break
                if tk[m]>0 and j>fb[m]*(fb[m]>0)-(fb[m]==0) and s*(hi-tk[m])>=0: px=tk[m]; why=3.; break
                v=s*(hi-ent[m])/rk[m]
                if v>best[m]: best[m]=v
                be,lk,tr=(beA,lkA,trA) if m<nc else (beC,lkC,trC)
                if m<nc or m>=2*nc:
                    if be>0 and best[m]>=be:
                        q=ent[m]+s*rk[m]*max(lk,best[m]-tr if tr>0 else -9.)
                        if s*(q-st[m])>0: st[m]=q
            if px==px: r=s*(px-ent[m])*qty[m]-qty[m]*px*(slip/2+FEE[c]); eq+=r; pn[m]+=r; T.append((float(h),float(c),s,pn[m],float(h-t0[m]),why,ref[m],float(m//nc),abs(ent[m]-st[m])/ent[m],ent[m],ix[m])); qty[m]=0; continue
            f=s*W[c,h]*qty[m]*CL[c,h]; eq-=f; pn[m]-=f
        if not rest[h]:
            for m in range(M):
                if qty[m]==0: continue
                c=m%nc; s=sd[m]; z=Sx[h,c]; out=0.
                if m<nc:
                    if z==z and s*z<-flip and h-t0[m]>=minhold: neg[m]+=1
                    elif z==z: neg[m]=0
                    if neg[m]>=conf: out=4.
                    elif h-t0[m]>=48 and not(z==z and s*z>=TH[h]): out=2.
                elif h-t0[m]>=hold: out=2.
                if out>0: px=CL[c,h]; r=s*(px-ent[m])*qty[m]-qty[m]*px*(slip/2+FEE[c]); eq+=r; pn[m]+=r; T.append((float(h),float(c),s,pn[m],float(h-t0[m]),out,ref[m],float(m//nc),abs(ent[m]-st[m])/ent[m],ent[m],ix[m])); qty[m]=0
        fl=0.;nA=0;nB=0;nC=0;na=0.;gr=0.
        for m in range(M):
            if qty[m]>0:
                v=CL[m%nc,h]*qty[m]; fl+=sd[m]*(CL[m%nc,h]-ent[m])*qty[m]; gr+=v
                if m<nc: nA+=1; na+=sd[m]*v
                elif m<2*nc: nB+=1
                else: nC+=1
        V=eq+fl; E[h-h0]=V; X[h-h0]=gr/V if V>0 else 0
        if V<.02: E[h-h0:]=max(V,0.); break
        while q0<len(jv) and jv[q0,0]<h: q0+=1
        if rest[h]: continue
        new=0; pend=0
        for sr in order:
            if sr==0:
                while ra>0 and nA<slA and nA+nB+nC<tot and new<perh:
                    b=-1;bz=0.
                    for c in range(nc):
                        z=Se[h,c]
                        if qty[c]>0 or qty[c+nc]>0 or qty[c+2*nc]>0 or CL[c,h]!=CL[c,h]: continue
                        if z==z and abs(z)>=TH[h] and abs(z)>bz and blk[h,0 if z>0 else 1]<1: bz=abs(z); b=c
                    if b<0: break
                    c=b; s=1. if Se[h,c]>0 else -1.; d=4*G[h,c]; N=min(ra*V/d*(1-blk[h,0 if s>0 else 1]),max(0.,net*ra*V-s*na))
                    if N<.02*V*min(1.,ra*10): break
                    p,fj=fill(P,c,h,s,CL[c,h],limA*d,wait,mkt)
                    fb[c]=fj
                    if p<0: break
                    new+=1; best[c]=0; neg[c]=0; rk[c]=p*d; qty[c]=N/p; ent[c]=p; sd[c]=s; st[c]=p*(1-s*d); tk[c]=0; t0[c]=h; co=N*(slip/2+FEE[c]); eq-=co; pn[c]=-co; ref[c]=V; na+=s*N; nA+=1; ix[c]=-1
            elif sr==1:
                while k0<len(ev) and ev[k0,0]<h-late: k0+=1
                k=k0
                while rb>0 and k<len(ev) and ev[k,0]<=h:
                    if not used[k] and nB<slB and nA+nB+nC<tot:
                        c=int(ev[k,1]); s=ev[k,2]; m=c+nc; p=CL[c,h]; q=0
                        for y in range(nc,2*nc):
                            if qty[y]>0 and sd[y]==s: q+=1
                        d=s*(p-ev[k,3])/p
                        if qty[m]==0 and qty[c]==0 and qty[c+2*nc]==0 and q<same and d>.003 and s*(p-ev[k,4])>0 and blk[h,0 if s>0 else 1]<1:
                            N=min(rb*V/d,V)*(1-blk[h,0 if s>0 else 1]); used[k]=True; fb[m]=0; best[m]=0; rk[m]=abs(p-ev[k,3]); qty[m]=N/p; ent[m]=p; sd[m]=s; st[m]=ev[k,3]; tk[m]=p+s*takeB*abs(p-ev[k,3]); t0[m]=h; co=N*(slip/2+FEE[c]); eq-=co; pn[m]=-co; ref[m]=V; nB+=1; ix[m]=k
                    k+=1
            else:
                k=q0
                while rc>0 and k<len(jv) and jv[k,0]==h:
                    if nC<slC and nA+nB+nC<tot and new<perh:
                        c=int(jv[k,1]); s=jv[k,2]; m=c+2*nc; p=CL[c,h]; q=0
                        for y in range(2*nc,M):
                            if qty[y]>0 and sd[y]==s: q+=1
                        d=s*(p-jv[k,3])/p
                        if qty[m]==0 and qty[c]==0 and qty[c+nc]==0 and q+pend<sameC and d>.003 and blk[h,0 if s>0 else 1]<1 and not(jv[k,5]>0 and s*(jv[k,5]-p)<minrr*s*(p-jv[k,3])):
                            p,fj=fill(P,c,h,s,p,limC*d,wait,mkt)
                            if p<0: nC+=1; pend+=1
                            if p<0 or s*(p-jv[k,3])/p<.003: k+=1; continue
                            fb[m]=fj
                            d=s*(p-jv[k,3])/p if mkt<2 else d; sl=p*(1-s*d); N=min(rc*V/d,cap*V)*(1-blk[h,0 if s>0 else 1]); new+=1; best[m]=0; rk[m]=p*d; qty[m]=N/p; ent[m]=p; sd[m]=s; st[m]=sl; tk[m]=(p*(1+s*takeC*d) if not(jv[k,5]>0) else jv[k,5]); t0[m]=h; co=N*(slip/2+FEE[c]); eq-=co; pn[m]=-co; ref[m]=V; nC+=1; ix[m]=k
                    k+=1
    return E,X,T
BLK0=np.zeros((SH+2,2))
def jev(Pm,q,E_,V_,YR_,Yok=None):
    """Кандидати судді на кожну годину: прогноз вище порога минулого року, від найкращого. Повертає година, монета, бік, стоп, прогноз."""
    STP=np.array([.35,.6,1.,1.7,3.]); hh=(E_+1)//12-1; o=[]
    for y in range(2023,2027):
        m=np.where(YR_==y)[0]; th=np.nanquantile(Pm[:,YR_==y-1],q) if y>2023 else np.nanquantile(Pm[:,m[:2160]],q); c,t,s,a=np.where(Pm[:,m]>=th); t=m[t]; sd=1.-2*s; h=hh[t]; ok=(h<CL0.shape[1])&(h<SH-2); c,t,s,a,sd,h=(z[ok] for z in(c,t,s,a,sd,h)); o.append(np.c_[h,c,sd,CL0[c,h]*(1-sd*V_[c,t]*STP[a]),Pm[c,t,s,a]])
    e=np.concatenate(o).astype('f8'); e=e[np.isfinite(e).all(1)]; return e[np.lexsort((-e[:,4],e[:,0]))]
def J(jv,ra=.01,rb=.005,rc=.005,slB=5,same=4,slC=6,sameC=4,takeB=5.,takeC=3.,hold=400,late=7,cap=2.,by='hand',slip=None,h0=None,feek=1.,minrr=1.,blk=None,tot=99,order=(0,2,1),Se=None,Ux=None,flip=0.,conf=1.,beA=0.,lkA=0.,trA=0.,beC=0.,lkC=0.,trC=0.,perh=99.,limA=0.,limC=0.,wait=1.,mkt=0.,minhold=0.):
    jv=jv if jv.shape[1]>5 else np.c_[jv,np.zeros(len(jv))]; h0=YH[2023] if h0 is None else h0; q=CL0 if by!='hand' else Q15
    return joint(P,W,q,S.astype('f8'),(S if Se is None else Se).astype('f8'),G.astype('f8'),TH[.95],FEE*feek,(SLIP if slip is None else slip),(U if Ux is None else Ux)[['h','c','sd','stop','level']].values.astype('f8'),jv,h0,SH-2,ra,rb,rc,4,slB,same,slC,sameC,30.,NIGHT if by=='hand' else NO,takeB,takeC,hold,late,cap,minrr,BLK0 if blk is None else blk,tot,np.array(order),(flip,conf,beA,lkA,trA,beC,lkC,trC,perh,limA,limC,wait,mkt,minhold))
def rep3(nm,R):
    E,X,T=R; T=np.array(T); r=np.diff(np.log(E[::24])); h0=YH[2023]; y=' '.join(f'{y}: {100*(E[min(YH[y+1]-h0,len(E))-1]/E[YH[y]-h0]-1):+.0f}%' for y in range(2023,2027)); n=[int((T[:,7]==k).sum()) for k in range(3)]; w=T[T[:,7]==2]; print(f'{nm:44s} {y} | DD {100*(1-E/np.maximum.accumulate(E)).max():.0f}% Шарп {r.mean()/r.std()*365**.5:.2f} | угод {n} суддя +{(w[:,3]>0).mean() if len(w) else 0:.0%} сер {np.mean(w[:,3]/w[:,6])*100 if len(w) else 0:+.2f}% | плече макс {X.max():.1f}',flush=True)
