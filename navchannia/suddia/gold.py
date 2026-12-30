import os,sys,struct,gzip; os.environ['G']='p'; sys.argv=['x']
from o2 import *; import o1; from o1 import feats,D as DD,S as S_
B=[lgb.Booster(model_file=f'fin_t{t}_{i}.txt') for t in(1,2) for i in range(3)]; z=np.load('pw.npz'); n=len(z['w0_0']); HX=[]
for i in range(20): o,h,l,c,v=(z[f'w{i}_{j}'].copy() for j in range(5)); q=z[f's{i}']; sv=np.where(q[:,0]>0,q[:,0],np.nan); HX.append((o,h,l,c,v,2*q[:,1]-sv,z[f'w{i}_6'],sv))
L=np.array([np.log(x[3]) for x in HX]); br={}
for w in(1,4,24,168): d=np.full_like(L,np.nan); d[:,w:]=L[:,w:]-L[:,:-w]; br[w]=np.nansum(d>0,0)/np.maximum(1,(~np.isnan(d)).sum(0))
mk=np.cumsum(np.nan_to_num(np.nanmean(np.diff(L,axis=1,prepend=L[:,:1]),0))); h=50809+1600-1; out=[]
nm='|'.join(x[2:] if x.startswith('i ') else x for x in NM).encode(); out.append(struct.pack('>H',len(nm))+nm)
for ci in range(20):
    o,hh,l,c,v,dl,oi,sv=HX[ci]; f,V_=feats(o,hh,l,c,v,dl,oi,np.nan_to_num(z[f'f{ci}'])/1e4,S_[:n,ci],L[0],br,mk,dv=sv); x=np.array([np.asarray(f[k],float)[h] for k in NM]); x[~np.isfinite(x)]=np.nan; vv=V_[h]; s=[]
    for sd in(0,1):
        y=x.astype('f4').copy(); 
        if sd: y=y*SGN; y=np.where(PL,1-y,y)
        for a in range(5): R=vv*STP[a]; s.append(np.nan if R>.4 or R<.002 else np.mean([b.predict(np.r_[y,STP[a],R,1-2*sd][None].astype('f4'))[0] for b in B]))
    out.append(struct.pack('>76d',S_[h,ci],vv,*x,*s))
gzip.open('/home/claude/radar-skalp/core/src/test/resources/suddia.bin.gz','wb').write(b''.join(out)); print('еталон готовий')
