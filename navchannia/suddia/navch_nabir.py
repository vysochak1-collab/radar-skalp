from o1 import *
z=np.load('pw.npz'); PM=D['P']; n=len(z['w0_0']); z0=time.time(); HX=[]
for i in range(20): o,h,l,c,v=(z[f'w{i}_{j}'].copy() for j in range(5)); q=z[f's{i}']; sv=np.where(q[:,0]>0,q[:,0],np.nan); HX.append((o,h,l,c,v,2*q[:,1]-sv,z[f'w{i}_6'],sv))
L=np.array([np.log(x[3]) for x in HX]); br={}
for w in(1,4,24,168): d=np.full_like(L,np.nan); d[:,w:]=L[:,w:]-L[:,:-w]; br[w]=np.where(np.isnan(d).all(0),np.nan,np.nansum(d>0,0)/np.maximum(1,(~np.isnan(d)).sum(0)))
mk=np.cumsum(np.nan_to_num(np.nanmean(np.diff(L,axis=1,prepend=L[:,:1]),0))); hi=np.arange(24*32,n-25); E=(hi+1)*12-1; FE=[];VO=[];LA=[]
for ci,k in enumerate(T20):
    o,h,l,c,v,dl,oi,sv=HX[ci]; a=int(np.argmax(np.isfinite(c))); f,V=feats(o,h,l,c,v,dl,oi,np.nan_to_num(z[f'f{ci}'])/1e4,S[:n,ci],L[0],br,mk,dv=sv); NM=list(f); x=np.stack([np.asarray(f[q],float)[hi] for q in NM],1); x[~np.isfinite(x)]=np.nan; x=x.astype('f4'); ok=(hi>a+750)&np.isfinite(V[hi])&(V[hi]>1e-4); x[~ok]=np.nan; vv=np.where(ok,V[hi],np.nan); p=PM[ci]; FE.append(x);VO.append(vv.astype('f4')); LA.append(lab(p[:,0].copy(),p[:,1].copy(),p[:,2].copy(),p[:,3].copy(),E,vv,4800)); print(k,round(np.isnan(x[-9000:]).mean(),4),round(time.time()-z0),flush=True)
np.savez('p.npz',X=np.stack(FE),V=np.stack(VO),E=E,NM=np.array(NM)); np.save('py.npy',np.stack(LA)); a=np.load('o.npz'); m=min(a['X'].shape[1],FE[2].shape[0]); 
for i,q in enumerate(NM): u=a['X'][2,30000:m,i];w=FE[2][30000:m,i]; g=np.isfinite(u)&np.isfinite(w); r=np.corrcoef(u[g],w[g])[0,1]; (r<.97) and print(q,round(r,2),np.nanmean(u).round(3),np.nanmean(w).round(3))
