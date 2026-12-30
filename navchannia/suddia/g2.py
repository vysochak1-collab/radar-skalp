import sys; sys.path[:0]=['/home/claude/scalp/ai/v7','/home/claude/scalp/ai/v6']
import numpy as np,pandas as pd,lightgbm as lgb,time
from st6 import fee,T0,cl
import os; GF=os.environ.get('G','o'); G=np.load(GF+'.npz'); X=G['X'];V=G['V'];E=G['E'];NM=[str(z) for z in G['NM']]; Y=np.load(GF+'y.npy',mmap_mode='r')   # монета×год×бік×стоп×тейк
STP=np.array([.35,.6,1.,1.7,3.]); TKS=[2,3,5,8,99]; nc,nt=X.shape[:2]; YR=pd.to_datetime(T0+(E+1)*300000,unit='ms').year.values
SGN=np.array([1. if (n.replace('i ','',1) if n.startswith('i ') else n)[0]!='s' else -1. for n in NM],'f4'); PL=np.array([(n[2:] if n.startswith('i ') else n)[0]=='p' for n in NM])
def feat(c,t,s,a,idx=None):
    x=X[c,t].copy(); m=s==1; x[m]=x[m]*SGN; x[m]=np.where(PL,1-x[m],x[m])
    if idx is not None: x=x[:,idx]
    return np.c_[x,STP[a],V[c,t]*STP[a],1.-2*s].astype('f4')
def cost(c,r): return (5e-4+2*fee[c])/r
PR=dict(objective='regression',learning_rate=.03,num_leaves=31,min_data_in_leaf=600,feature_fraction=.5,bagging_fraction=.5,bagging_freq=1,lambda_l2=20,verbosity=-1,num_threads=2)
def sample(y,n,rng,tk):
    t1=np.searchsorted(E,E[YR==y][0]-4800); c=rng.integers(0,nc,3*n);t=rng.integers(0,t1,3*n);s=rng.integers(0,2,3*n);a=rng.integers(0,5,3*n); r=np.full(3*n,np.nan)
    o=np.lexsort((t,c)); c,t,s,a=c[o],t[o],s[o],a[o]
    for k in range(nc): m=c==k; r[m]=np.asarray(Y[k])[t[m],s[m],a[m],tk]
    ok=~np.isnan(r); c,t,s,a,r=(z[ok] for z in(c,t,s,a,r)); p=rng.permutation(len(r))[:n]; c,t,s,a,r=(z[p] for z in(c,t,s,a,r)); return c,t,s,a,np.clip(r-cost(c,V[c,t]*STP[a]),-3,TKS[tk] if TKS[tk]<50 else 12)
def run(idx,tk,n=500000,seeds=1,trees=300,pr={}):
    P=np.full((nc,nt,2,5),np.nan,'f4')
    for y in range(2023,2027):
        rng=np.random.default_rng(y); B=[]
        for sd in range(seeds): c,t,s,a,r=sample(y,n,rng,tk); B.append(lgb.train({**PR,**pr,'seed':sd},lgb.Dataset(feat(c,t,s,a,idx),r,free_raw_data=True),trees))
        te=np.where(YR==y)[0]
        for k in range(nc):
            for s in(0,1):
                for a in range(5):
                    z=feat(np.full(len(te),k),te,np.full(len(te),s),np.full(len(te),a),idx); p=sum(b.predict(z) for b in B)/seeds; p[~np.isfinite(np.asarray(Y[k])[te,s,a,tk])]=np.nan; P[k,te,s,a]=p
    return P,B
def rep(P,tk,nm):
    C=np.arange(nc)[:,None,None,None]; R=np.asarray(Y[...,tk])-cost(C,V[:,:,None,None]*STP); 
    for q in(.9,.97,.99):
        o=[];w=[];v=[]
        for y in range(2023,2027):
            m=YR==y; p=P[:,m]; th=np.nanquantile(p[:,::3],q); z=p>=th; r=np.clip(R[:,m][z],-3,30); o.append(r.mean()); v.append(r); w.append((np.broadcast_to(E[m][None,:,None,None],p.shape)[z]//2016).astype(int))
        v=np.concatenate(v);w=np.concatenate(w); print(f'  {nm:34s} верхні {1-q:.0%}:',' '.join(f'{a:+.3f}' for a in o),f'| {v.mean():+.3f} t{cl(v,w)[1]:+.1f} плюс {(v>0).mean():.0%}',flush=True)
if __name__=='__main__':
    z0=time.time(); b=[i for i,n in enumerate(NM) if not n.startswith('i ')]; al=list(range(len(NM)))
    for nm,ix in(('без нових індикаторів',b),('з новими індикаторами',al)):
        for tk in(1,2):
            P,B=run(ix,tk); rep(P,tk,f'{nm}, тейк {TKS[tk]}R'); np.save(f'P_{"b" if ix is b else "i"}{tk}.npy',P); print(round(time.time()-z0),flush=True)
    im=pd.Series(B[-1].feature_importance('gain'),NM+['стоп σ','ризик','бік']).sort_values(ascending=False); print((im/im.sum()).head(30).round(3).to_dict())
