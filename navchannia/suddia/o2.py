from g2 import *
OI=[i for i,n in enumerate(NM) if n.startswith('n OI')]; DL=[i for i,n in enumerate(NM) if 'дельт' in n]; AI=[i for i,n in enumerate(NM) if 'оцінка' in n]; BASE=[i for i,n in enumerate(NM) if not n.startswith('i ')]
def drop(x,rng,idx=None):
    pos=(lambda L:[L_ for L_ in L]) if idx is None else (lambda L:[idx.index(i) for i in L if i in idx])
    for L,p in((OI,.2),(DL,.1),(AI,.05)): m=rng.random(len(x))<p; q=pos(L); x[np.ix_(m,q)]=np.nan
    return x
def one(y,sd,tk,idx=None,n=600000,trees=350):
    rng=np.random.default_rng(y*100+sd); c,t,s,a,r=sample(y,n,rng,tk); return lgb.train({**PR,'seed':sd},lgb.Dataset(drop(feat(c,t,s,a,idx),rng,idx),r),trees)
def predict(b,te,idx=None,kill=()):
    P=np.full((nc,len(te),2,5),np.nan,'f4')
    for k in range(nc):
        g=np.where(V[k,te]>0)[0]
        if not len(g): continue
        for s in(0,1):
            z=feat(np.full(len(g),k),te[g],np.full(len(g),s),np.zeros(len(g),int),idx); 
            for q in kill: z[:,q]=np.nan
            j=z.shape[1]-3
            for a in range(5): z[:,j]=STP[a]; z[:,j+1]=V[k,te[g]]*STP[a]; p=b.predict(z); r=V[k,te[g]]*STP[a]; p[(r>.4)|(r<.002)]=np.nan; P[k,g,s,a]=p
    return P
if __name__=='__main__':
    for job in sys.argv[1:]:
        nm,tk,sd=job.split(':'); tk,sd=int(tk),int(sd); idx=BASE if nm=='base' else None; P=np.full((nc,nt,2,5),np.nan,'f4'); z0=time.time()
        for y in range(2023,2027): b=one(y,sd,tk,idx); te=np.where(YR==y)[0]; P[:,te]=predict(b,te,idx); b.save_model(f'm{GF}_{nm}{tk}_{sd}_{y}.txt')
        np.save(f'O{GF}_{nm}{tk}_{sd}.npy',P); rep(P,tk,f'{job} {time.time()-z0:.0f}с')
