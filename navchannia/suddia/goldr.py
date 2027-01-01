from j8t import *; import gzip,struct
k=B(deep=1.,mixed=1.); a=YH[2025]+24*30; z=a+24*40; r=.02
# у вікні має бути й заборона й половинний обсяг за станом ринку: зсуваємо їх штучно на кілька діб
kk=np.zeros_like(k); kk[a+100:a+160]=1; kk[a+300:a+720,1]=.5
ev=ub(.33); ev=ev[(ev.h>=a)&(ev.h<z)]; jj=jv[(jv[:,0]>=a)&(jv[:,0]<z)]; Sx=S.copy(); Se=ai(X,.3)
E,Xx,T=joint(P,W,CL0,Sx.astype('f8'),Se.astype('f8'),G.astype('f8'),TH[.95],FEE,SLIP,ev[['h','c','sd','stop','level']].values.astype('f8'),np.c_[jj,np.zeros(len(jj))],a,z,r,r/2,r/2,4,5,4,6,4,30.,NO,5.,5.,400,7,2.,1.,kk,5,np.array((0,2,1))); T=np.array(T); print('угод',len(T),[int((T[:,7]==q).sum()) for q in range(3)],E[-1],'суддя кандидатів',len(jj))
with gzip.open('/home/claude/radar-skalp/core/src/test/resources/rakhunok.bin.gz','wb') as f:
    f.write(struct.pack('>iiiii',a,z-a,len(T),len(ev),len(jj)))
    for y in(P[:,a*12:z*12],Sx[a:z],Se[a:z],G[a:z],W[:,a:z],FEE,kk[a:z]): f.write(np.asarray(y,'>f8').tobytes())
    f.write(struct.pack('>d',TH[.95][a])); f.write(np.asarray(E,'>f8').tobytes()); f.write(np.asarray(T[:,[0,1,2,3,4,5,7]],'>f8').tobytes()); f.write(np.asarray(ev[['h','c','sd','stop','level','touch','volr']].values,'>f8').tobytes()); f.write(np.asarray(jj,'>f8').tobytes())
