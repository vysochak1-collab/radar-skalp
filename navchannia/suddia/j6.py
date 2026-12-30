from j5 import *
M=(M1+M2)/2; X=np.nanmax(M,3); jv=jev(M,.97,E_,V_,YR_); Ub=ub(.33); Se=ai(X,.3); base=dict(takeC=5.,Ux=Ub,Se=Se)
z=pd.read_parquet('z.parquet').sort_values(['c','tf','sd','e','W']).drop_duplicates(['c','tf','sd','e']); T67={q:pq(X,q) for q in(.33,.5,.67,.8,.9)}
def sw(tfs,q,lo=0.,hi=99.,own=True):
    g=z[z.tf.isin(tfs)].copy(); g['h']=np.ceil((g.e+1)/12).astype(int)-1; i=g.h.values-H0; ok=(i>=0)&(i<X.shape[1])&(g.h.values<SH-2); g=g[ok]; i=i[ok]; s=(g.sd.values<0).astype(int); j=X[g.c.values,i,s]; rr=(g.dt/g.ds).values; k=(j>=T67[q][i])&(rr>=lo)&(rr<hi); g=g[k];j=j[k]; p=np.load('px5.npy',mmap_mode='r') if 0 else None
    import v7px; P0=v7px.C[g.c.values,g.e.values]; st=P0*(1-g.sd.values*g.ds.values); tk=P0*(1+g.sd.values*g.dt.values); e=np.c_[g.h.values,g.c.values,g.sd.values,st,j,tk].astype('f8'); return e[np.lexsort((-e[:,4],e[:,0]))]
def mix(a,b,first='j'): a=np.c_[a,np.zeros(len(a))] if a.shape[1]<6 else a; x=np.concatenate([a,b]); o=np.r_[np.zeros(len(a)),np.ones(len(b))]; return x[np.lexsort((-x[:,4],o if first=='j' else -o,x[:,0]))]
if __name__=='__main__':
    rep3('база 2.0: суддя+пробої+ШІ',J(jv,**base))
    for tf in((3,),(1,3),(1,)):
        for q in(.5,.67,.8):
            for lo in(0.,2.): e=sw(tf,q,lo); rep3(f'лише зняття стопів ТФ{tf} суддя≥{q} RR≥{lo}',J(e,ra=0,rb=0,takeC=5.,minrr=max(1.,lo)))
    for tf in((3,),(1,3)):
        for q in(.67,.8): 
            e=sw(tf,q,2.); m=mix(jv,e); rep3(f'разом: + зняття {tf} ≥{q}, слоти 6/4',J(m,**base)); rep3(f'   слоти 8/5',J(m,slC=8,sameC=5,**base)); f=e.copy(); f[:,5]=0; rep3(f'   тейк 5R замість вершини',J(mix(jv,f),slC=8,sameC=5,**base))
    rep3('суддя без зняття, слоти 8/5',J(jv,slC=8,sameC=5,**base))
