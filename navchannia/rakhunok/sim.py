import sys; sys.path[:0]=['/home/claude/scalp/ai/v3','/home/claude/scalp/ai/v2','/home/claude/scalp/ai']
import numpy as np,numba as nb
D=np.load('/home/claude/scalp/ai/rr/d.npz'); S,G,P,F=D['S'],D['G'],D['P'],D['F']; T20='BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT PEPE SUI ENA ARB FET ZEC TAO NEAR WLD'.split()
YH={y:int((np.datetime64(f'{y}-01-01T00')-np.datetime64('2021-01-01T00')).astype('timedelta64[h]').astype(int)) for y in range(2021,2028)}
FEE=np.zeros(20); 
for c,f in(('BTC',1),('ETH',3),('XRP',2),('ZEC',4),('TAO',2),('DOGE',1),('LINK',1),('AVAX',2),('PEPE',2),('ENA',2),('WLD',2)): FEE[T20.index(c)]=f/1e4
SLIP=5/1e4
@nb.njit(cache=True)
def trade(P,F,S,e,sd,g,stop,take,act,dist,be,hold,flip,fmin,pull,pw,chk):
    """Одна угода на 5-хв шляху. g — σ за 4 год. Повертає рух у наш бік, свічку входу й виходу, причину, MFE, MAE (у σ). Причини: 0 час,1 стоп,2 тейк,3 трейлінг/бу,4 ШІ передумав,5 не увійшли."""
    n=P.shape[0]; p=P[e,3]; i0=e
    if pull>0:           # лімітний вхід на відкаті
        L=p*(1-sd*pull*g); ok=False
        for j in range(e+1,min(e+pw+1,n)):
            if sd*(P[j,2 if sd>0 else 1]-L)<=0: p=L; i0=j; ok=True; break
        if not ok: return 0.,e+pw,e+pw,5,0.,0.
    st=-stop*g; best=0.; worst=0.; tr=False; fu=0.
    for j in range(i0+1,min(i0+hold*12+1,n)):
        o=sd*(P[j,0]/p-1); hi=sd*(P[j,1 if sd>0 else 2]/p-1); lo=sd*(P[j,2 if sd>0 else 1]/p-1)
        if j%12==0: fu+=sd*F[j//12-1] if j//12-1<F.shape[0] else 0.
        worst=min(worst,lo)
        if lo<=st: return min(st,o)-fu,i0,j,(3 if tr else 1),best/g,worst/g
        if take>0 and hi>=take*g: return max(take*g,o)-fu,i0,j,2,best/g,worst/g
        best=max(best,hi)
        if be>0 and best>=be*g and st<0: st=max(st,0.0005); tr=True
        if act>0 and best>=act*g: 
            q=best-dist*g
            if q>st: st=q; tr=True
        if j%12==11:
            h=j//12; k=(j-i0)//12; cl=sd*(P[j,3]/p-1)
            if flip>-90 and k>=fmin and h<S.shape[0] and S[h]==S[h] and sd*S[h]<flip: return cl-fu,i0,j,4,best/g,worst/g
            if chk>-90 and k==1 and cl<chk*g: return cl-fu,i0,j,4,best/g,worst/g
    j=min(i0+hold*12,n-1); return sd*(P[j,3]/p-1)-fu,i0,j,0,best/g,worst/g
def thr(q):   # поріг сили лише з минулих років (2023 — свій)
    a=np.abs(S); t=np.full(len(S),np.inf)
    for y in range(2023,2027): b=a[YH[2023]:YH[y]] if y>2023 else a[YH[2023]:YH[2024]]; t[YH[y]:YH[y+1]]=np.nanquantile(b,q)
    return t
TH={q:thr(q) for q in(.8,.9,.95,.98)}
DEF=dict(stop=2.,take=0.,act=0.,dist=0.,be=0.,hold=4,flip=-99.,fmin=1,pull=0.,pw=12,chk=-99.)
def run(q=.95,coins=range(20),**k):
    """Усі сигнали, одна позиція на монету. Повертає масив: чистий рух, σ, година, монета, бік, сила, години в угоді, причина, MFE, MAE."""
    a={**DEF,**k}; v=[a[x] for x in('stop','take','act','dist','be','hold','flip','fmin','pull','pw','chk')]; O=[]
    for c in coins:
        idx=np.flatnonzero(np.abs(S[:,c])>=TH[q][:len(S)]); free=0
        for h in idx:
            e=(h+1)*12-1
            if e<free or e+12>=P.shape[1] or not np.isfinite(P[c,e,3]): continue
            sd=1. if S[h,c]>0 else -1.; g=float(G[h,c]); r,i0,j,w,mf,ma=trade(P[c],F[c],S[:,c],e,sd,g,*v)
            if w!=5: O.append((r-SLIP*(1 if a['pull']==0 else .6)-2*FEE[c],g,h,c,sd,abs(S[h,c]),(j-i0)/12,w,mf,ma)); free=j+1
            else: free=e+1
    return np.array(O)
def cl(v,w): b=np.bincount(w-w.min(),v); m=np.bincount(w-w.min()); u=v.mean(); return u,u/(((b-u*m)**2).sum()**.5/len(v)+1e-12)
def show(tag,O,risk=None):
    h=O[:,2].astype(int); e=h<YH[2025]; o=[]
    for nm,m in(('23–24',e),('25–26',~e)):
        r=O[m,0]*1e4; w=h[m]//168
        if len(r)<20: o.append(f'{nm}: {len(r)}'); continue
        u,t=cl(r,w); R=O[m,0]/(O[m,1]*(risk or 1)); o.append(f"{nm}: {len(r)} угод {100*(r>0).mean():.0f}% {u:+.1f}бп t{t:+.1f} PF {r[r>0].sum()/-r[r<0].sum():.2f} RR {r[r>0].mean()/-r[r<0].mean():.2f} {R.mean():+.3f}R")
    print(f'{tag:46s}',' | '.join(o),flush=True)
