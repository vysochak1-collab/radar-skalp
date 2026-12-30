from biko import *; import glob,os,sys
from f3 import OFF; from stat5 import cl; np.seterr(all='ignore')
A=[];own=set(k+'USDT' for k in T20)
for f in sorted(glob.glob('/home/claude/scalp/ai/v3/a/*.npz')):
    nm=os.path.basename(f)[:-4]; z=np.load(f); X=z['P'] if 'P' in z.files else z['S']; X=X[:,:5].astype('f8')
    ok=np.isfinite(X[:,3])&(X[:,3]>0); 
    if ok.sum()<2000: continue
    a=int(np.argmax(ok)); b=len(ok)-int(np.argmax(ok[::-1])); X=X[a:b].copy(); fv=pd.Series(X[:,3]).ffill().values; q0=np.isnan(X[:,3]); X[q0,:4]=fv[q0][:,None]; X[np.isnan(X[:,4]),4]=0
    for tn,q in((3,4),(4,24)):
        s=(-a)%q; n=(len(X)-s)//q; 
        if n<120: continue
        w=X[s:s+n*q].reshape(n,q,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1); lv=pd.Series(c*v).rolling(int(720/q),min_periods=5).mean().values
        for e in scan(o,h,l,c,v,-1.)+[(*x[:8],-x[8],*x[9:14],-x[14],*x[15:]) for x in scan(-o,-l,-h,-c,v,1.)]:
            if e[0] not in(0.,1.): continue
            i=int(e[16]); e1=s+(i+1)*q-1; r=walk(X[:,0],X[:,1],X[:,2],X[:,3],e1,e[17],e[14],RR,q*(100 if tn==3 else 30)); A.append((nm in own,tn,e[0],e[17],e[2],e[3],a+e1,abs(X[e1,3]-e[14])/X[e1,3],lv[i],hash(nm)%10**6,*r[:5]))
d=pd.DataFrame(A,columns='own tf type sd touch volr h risk liq coin r1 r2 r3 r5 rt'.split()); d.to_parquet('arx.parquet')
