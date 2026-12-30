from pb import *; from biko import scan; from f3 import mexc,T20 as TM
import gzip,struct
SH=len(S)
def events():
    A=[]
    for ci,k in enumerate(TM):
        X=mexc(k)['P'][:,:5]; ok=np.isfinite(X[:,3]); a=int(np.argmax(ok)); f=pd.Series(X[:,3]).ffill().values; z=~ok; X=X.copy(); X[z,:4]=f[z][:,None]; X[np.isnan(X[:,4]),4]=0; s=-(-a//4)*4; n=(len(X)-s)//4; w=X[s:s+4*n].reshape(n,4,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1)
        for e in scan(o,h,l,c,v,-1.)+[(*x[:8],-x[8],*x[9:14],-x[14],*x[15:]) for x in scan(-o,-l,-h,-c,v,1.)]:
            if e[0]==1.: i=int(e[16]); A.append((s+i*4+3,ci,e[17],e[14],e[2],e[3],e[8],c[i]))
    return pd.DataFrame(A,columns='h c sd stop touch volr level close'.split()).sort_values(['h','volr'],ascending=[True,False])
@nb.njit(cache=True)
def shared(P,W,CL,Sx,G,TH,FEE,slip,ev,h0,h1,ra,rb,slA,slB,same,net,rest,against,takeR,hold,late,useA,useB,excl):
    """Спільний рахунок. kind 0 — ШІ, 1 — пробій. ev: година закриття 4-год свічки, монета, бік, стоп, рівень. rest[h]=1 — ніч: жодних команд, стоп і тейк працюють."""
    nc=20; M=2*nc; eq=1.; E=np.ones(h1-h0); qty=np.zeros(M);ent=np.zeros(M);sd=np.zeros(M);st=np.zeros(M);tk=np.zeros(M);t0=np.zeros(M,np.int64);pn=np.zeros(M);ref=np.zeros(M); T=[]; k0=0; used=np.zeros(len(ev),np.bool_)
    for h in range(h0,h1):
        for m in range(M):
            if qty[m]==0: continue
            c=m%nc; s=sd[m]; px=np.nan; why=0.
            for j in range(h*12,h*12+12):
                lo=P[c,j,2 if s>0 else 1]; hi=P[c,j,1 if s>0 else 2]
                if s*(lo-st[m])<=0: px=st[m] if s*(P[c,j,0]-st[m])>0 else P[c,j,0]; why=1.; break
                if tk[m]>0 and s*(hi-tk[m])>=0: px=tk[m]; why=3.; break
            if px==px: r=s*(px-ent[m])*qty[m]-qty[m]*px*(slip/2+FEE[c]); eq+=r; pn[m]+=r; T.append((h,c,s,pn[m],h-t0[m],why,ref[m],m//nc)); qty[m]=0; continue
            f=s*W[c,h]*qty[m]*CL[c,h]; eq-=f; pn[m]-=f
        if not rest[h]:
            for m in range(M):
                if qty[m]==0: continue
                c=m%nc; s=sd[m]; z=Sx[h,c]; out=0.
                if m<nc:
                    if z==z and s*z<0: out=4.
                    elif h-t0[m]>=48 and not(z==z and s*z>=TH[h]): out=2.
                elif h-t0[m]>=hold: out=2.
                if out>0: px=CL[c,h]; r=s*(px-ent[m])*qty[m]-qty[m]*px*(slip/2+FEE[c]); eq+=r; pn[m]+=r; T.append((h,c,s,pn[m],h-t0[m],out,ref[m],m//nc)); qty[m]=0
        fl=0.;nA=0;nB=0;na=0.
        for m in range(M):
            if qty[m]>0:
                fl+=sd[m]*(CL[m%nc,h]-ent[m])*qty[m]
                if m<nc: nA+=1; na+=sd[m]*CL[m%nc,h]*qty[m]
                else: nB+=1
        V=eq+fl; E[h-h0]=V
        if V<.05: E[h-h0:]=V; break
        if rest[h]: continue
        if useA:
            while nA<slA:
                b=-1;bz=0.
                for c in range(nc):
                    z=Sx[h,c]
                    if qty[c]>0 or (excl and qty[c+nc]>0) or CL[c,h]!=CL[c,h]: continue
                    if z==z and abs(z)>=TH[h] and abs(z)>bz: bz=abs(z); b=c
                if b<0: break
                c=b; s=1. if Sx[h,c]>0 else -1.; d=4*G[h,c]; N=min(ra*V/d,max(0.,net*ra*V-s*na))
                if N<.02*V*min(1.,ra*10): break
                p=CL[c,h]; qty[c]=N/p; ent[c]=p; sd[c]=s; st[c]=p*(1-s*d); tk[c]=0; t0[c]=h; co=N*(slip/2+FEE[c]); eq-=co; pn[c]=-co; ref[c]=V; na+=s*N; nA+=1
        if useB:
            while k0<len(ev) and ev[k0,0]<h-late: k0+=1
            k=k0
            while k<len(ev) and ev[k,0]<=h:
                if not used[k] and nB<slB:
                    c=int(ev[k,1]); s=ev[k,2]; m=c+nc; p=CL[c,h]; z=Sx[h,c]; q=0
                    for y in range(nc,M):
                        if qty[y]>0 and sd[y]==s: q+=1
                    d=s*(p-ev[k,3])/p
                    if qty[m]==0 and not(excl and qty[c]>0) and q<same and d>.003 and s*(p-ev[k,4])>0 and not(z==z and s*z<-against):
                        N=min(rb*V/d,V); used[k]=True
                        qty[m]=N/p; ent[m]=p; sd[m]=s; st[m]=ev[k,3]; tk[m]=p+s*takeR*abs(p-ev[k,3]); t0[m]=h; co=N*(slip/2+FEE[c]); eq-=co; pn[m]=-co; ref[m]=V; nB+=1
                k+=1
    return E,T
KYIV=(np.arange(SH)+1+2+0)%24   # година рішення h+1 за UTC; +2 зимовий, літній +1 нижче
dts=pd.date_range('2021-01-01 01:00',periods=SH,freq='h',tz='UTC').tz_convert('Europe/Kyiv').hour.values; NIGHT=((dts>=1)&(dts<9)); NO=np.zeros(SH,bool)
if os.path.exists('evm.parquet'): EV=pd.read_parquet('evm.parquet')
else: EV=events(); EV.to_parquet('evm.parquet')
R4=EV[(EV.touch>=2)&(EV.volr>=2)&(EV.h<SH-1)]
def go(ev=R4,ra=.01,rb=.005,slB=6,same=4,rest=NO,P_=None,h0=None,h1=None,against=4.01,takeR=5.,hold=400,late=7,A=True,B=True,excl=True,Sx=None,slip=None):
    h0=YH[2023] if h0 is None else h0; h1=h1 or SH-2; return shared(P if P_ is None else P_,W,CL,(S if Sx is None else Sx).astype('f8'),G.astype('f8'),TH[.95],FEE,SLIP if slip is None else slip,ev[['h','c','sd','stop','level']].values.astype('f8'),h0,h1,ra,rb,4,slB,same,30.,rest,against,takeR,hold,late,A,B,excl)
def rp(t,R,h0=None,ys=P1[1:]):
    E,T=R; T=np.array(T); n=[(T[:,7]==k).sum() for k in(0,1)]; print(f'{t:46s}',fm(st2(E,YH[2023] if h0 is None else h0,ys)),'| угод ШІ/пробій',*n,flush=True)
