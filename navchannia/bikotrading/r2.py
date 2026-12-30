from razom import *
base=dict(slB=4,same=3,against=99.); CL0=CL.copy()
Q15=np.full_like(CL,np.nan); idx=np.arange(CL.shape[1])*12+14; ok=idx<P.shape[1]; Q15[:,ok]=P[:,idx[ok],3]; Q15=pd.DataFrame(Q15.T).ffill().values.T.copy()
def hand(**k):
    global CL; 
    import razom; razom.CL=Q15; r=go(rest=NIGHT,**{**base,**k}); razom.CL=CL0; return r
def yrs(E): h0=YH[2023]; return ' '.join(f'{y}: {100*(E[min(YH[y+1]-h0,len(E))-1]/E[YH[y]-h0]-1):+.0f}%' for y in range(2023,2027))
for r in(.005,.01,.02,.03):
    for nm,f,b in(('24/7 ШІ',go,False),('24/7 разом',go,True),('руками ШІ',hand,False),('руками разом',hand,True)):
        E,T=f(ra=r,rb=r/2,B=b,**({} if f is hand else base)); rp(f'{100*r}% {nm}',(E,T)); print('      ',yrs(E),'гірша просадка',round(100*(1-E/np.maximum.accumulate(E)).max()),'%')
E,T=go(**base); T=np.array(T); b=T[T[:,7]==1]; w=b[:,3]>0; R=b[:,3]/b[:,6]; y=np.searchsorted([YH[k] for k in range(2024,2028)],b[:,0],'right')+2023; print('пробої: угод',len(b),'у плюс',w.mean().round(2),'RR',round(R[w].mean()/-R[~w].mean(),2),'медіана год',np.median(b[:,4]),'причини',np.unique(b[:,5],return_counts=True),'по роках R',[(k,(y==k).sum(),round(100*R[y==k].sum(),1)) for k in range(2023,2027)],'LONG/SHORT',[(round(100*R[b[:,2]==s].sum(),1),(b[:,2]==s).sum()) for s in(1,-1)])
a=T[T[:,7]==0]; print('ШІ угод',len(a),(a[:,3]>0).mean().round(2)); m=np.array([E[min((i+1)*730,len(E)-1)]/E[i*730]-1 for i in range(len(E)//730)]); print('місяців у плюс',(m>0).sum(),len(m),'гірший',m.min().round(3))
# 500 свічок досить?
bad=0;tot=0
for ci,k in list(enumerate(TM))[:20]:
    X=mexc(k)['P'][:,:5]; g=np.isfinite(X[:,3]); a0=int(np.argmax(g)); f=pd.Series(X[:,3]).ffill().values; X=X.copy(); z=~g; X[z,:4]=f[z][:,None]; X[np.isnan(X[:,4]),4]=0
    for h in R4[(R4.c==ci)&(R4.h>a0+2100)].h.values[-15:]:
        x=X[h+1-1992:h+1].reshape(-1,4,5); o,hh,l,c,v=x[:,0,0].copy(),x[:,:,1].max(1),x[:,:,2].min(1),x[:,-1,3].copy(),x[:,:,4].sum(1); r=R4[(R4.c==ci)&(R4.h==h)].iloc[0]
        e=[(q[17],q[14],q[2],q[3],q[8]) for q in scan(o,hh,l,c,v,-1.) if q[0]==1 and q[16]==len(c)-1]+[(q[17],-q[14],q[2],q[3],-q[8]) for q in scan(-o,-l,-hh,-c,v,1.) if q[0]==1 and q[16]==len(c)-1]; tot+=1; bad+=not any(abs(q[0]-r.sd)<.1 and abs(q[1]/r.stop-1)<1e-6 and q[2]==r.touch for q in e)
print('перевірка на 498 свічках: розбіжностей',bad,'із',tot)
# еталон
a=YH[2025]+24*30; b=a+24*40; r=.02; ev=R4[(R4.h>=a)&(R4.h<b)]; E,T=go(ra=r,rb=r/2,h0=a,h1=b,**base,ev=ev); T=np.array(T); print('еталон угод',len(T),'пробоїв',(T[:,7]==1).sum(),E[-1])
RES='/home/claude/radar-skalp/core/src/test/resources/'
with gzip.open(RES+'rakhunok.bin.gz','wb') as f:
    f.write(struct.pack('>iiii',a,b-a,len(T),len(ev)))
    for z in(P[:,a*12:b*12],S[a:b],G[a:b],W[:,a:b],FEE): f.write(np.asarray(z,'>f8').tobytes())
    f.write(struct.pack('>d',TH[.95][a])); f.write(np.asarray(E,'>f8').tobytes()); f.write(np.asarray(T[:,[0,1,2,3,4,5,7]],'>f8').tobytes()); f.write(np.asarray(ev[['h','c','sd','stop','level','touch','volr']].values,'>f8').tobytes())
with gzip.open(RES+'probii.bin.gz','wb') as f:
    for ci in(0,2,11):
        k=TM[ci]; X=mexc(k)['P'][-8000:,:5].copy(); n=2000; h0_=len(mexc(k)['P'])-8000; assert h0_%4==0 or True; s=(-h0_)%4; X=X[s:]; h0_+=s; n=len(X)//4; X=pd.DataFrame(X[:4*n]).ffill().values; w=X.reshape(n,4,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1)
        A=sorted([(q[16],q[17],q[8],q[14],q[2],q[3]) for q in scan(o,h,l,c,v,-1.) if q[0]==1]+[(q[16],q[17],-q[8],-q[14],q[2],q[3]) for q in scan(-o,-l,-h,-c,v,1.) if q[0]==1]); f.write(struct.pack('>iii',h0_,n,len(A))); f.write(np.asarray(np.c_[o,h,l,c,v],'>f8').tobytes()); f.write(np.asarray(A,'>f8').tobytes()); print(k,n,len(A))
import os; print(os.path.getsize(RES+'rakhunok.bin.gz'),os.path.getsize(RES+'probii.bin.gz'))
