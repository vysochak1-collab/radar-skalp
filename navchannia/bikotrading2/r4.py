from r3c import *
S6=mk(P2,'six'); U=un(R4,S6); b=dict(slB=5,same=4,against=99.)
for r in(.005,.01,.02,.03):
    for nm,f in(('24/7',go),('руками',hand)): print(r,nm,yrs(f(U,ra=r,rb=r/2,**b)))
R=go(U,**b); T=np.array(R[1]); q=T[T[:,7]==1]; w=q[:,3]>0; print('подієвих',len(q),w.mean(),np.median(q[:,4]))
# чи досить 498 свічок
bad=tot=0
for ci,k in enumerate(TM):
    X=mexc(k)['P'][:,:5]; g=np.isfinite(X[:,3]); a0=int(np.argmax(g)); f=pd.Series(X[:,3]).ffill().values; X=X.copy(); z=~g; X[z,:4]=f[z][:,None]; X[np.isnan(X[:,4]),4]=0
    for r in P2[(P2.c==ci)&(P2.h>a0+2100)].tail(15).itertuples():
        x=X[r.h+1-1992:r.h+1].reshape(-1,4,5); o,h,l,c,v=x[:,0,0].copy(),x[:,:,1].max(1),x[:,:,2].min(1),x[:,-1,3].copy(),x[:,:,4].sum(1); O=(o,h,l,c) if r.sd>0 else(1/o,1/l,1/h,1/c); e=[q for q in K.swing(*O,v,v*0+1.,v*0+1.,1.) if q[0]==3. and q[1]==len(c)-1 and q[5]>=2]; tot+=1; bad+=not e
print('498 свічок: розбіжностей',bad,'із',tot)
SRC='/home/claude/radar-skalp/core/src/test/resources/'
a=YH[2025]+24*30; z=a+24*40; r=.02; ev=U[(U.h>=a)&(U.h<z)]; E,T=go(ra=r,rb=r/2,h0=a,h1=z,**b,ev=ev); T=np.array(T); print('еталон угод',len(T),'подієвих',(T[:,7]==1).sum(),E[-1],'подій',len(ev))
with gzip.open(SRC+'rakhunok.bin.gz','wb') as f:
    f.write(struct.pack('>iiii',a,z-a,len(T),len(ev)))
    for y in(P[:,a*12:z*12],S[a:z],G[a:z],W[:,a:z],FEE): f.write(np.asarray(y,'>f8').tobytes())
    f.write(struct.pack('>d',TH[.95][a])); f.write(np.asarray(E,'>f8').tobytes()); f.write(np.asarray(T[:,[0,1,2,3,4,5,7]],'>f8').tobytes()); f.write(np.asarray(ev[['h','c','sd','stop','level','touch','volr']].values,'>f8').tobytes())
with gzip.open(SRC+'proshtov.bin.gz','wb') as f:
    for ci in(0,2,11):
        M=mexc(TM[ci])['P']; X=M[-8000:,:5].copy(); h0_=len(M)-8000; s=(-h0_)%4; X=X[s:]; h0_+=s; n=len(X)//4; X=pd.DataFrame(X[:4*n]).ffill().values; w=X.reshape(n,4,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1); aa=K.base(h,l,c,v,v)[0]; A=[]
        for sd,O in((1,(o,h,l,c)),(-1,(1/o,1/l,1/h,1/c))):
            for e in K.swing(*O,v,v*0+1.,v*0+1.,1.):
                if e[0]==3.: i=int(e[1]); lv=O[3][i]/(1+e[6]/100); A.append((i,sd,lv if sd>0 else 1/lv,l[i-5:i+1].min()-.1*aa[i] if sd>0 else h[i-5:i+1].max()+.1*aa[i],e[8],e[5]))
        A.sort(); f.write(struct.pack('>iii',h0_,n,len(A))); f.write(np.asarray(np.c_[o,h,l,c,v],'>f8').tobytes()); f.write(np.asarray(A,'>f8').tobytes()); print(TM[ci],n,len(A))
