from z21 import *
b=blk.copy(); b[:SH][R21==4,1]=.5
for m in(0,1,2,3,4):
    for q in(.005,.01,.015,.02,.03,.04,.05):
        E,X_,T=run(q,tot=m or 99,blk=b); T=np.array(T); y=[100*(at(E,z+1)/at(E,z)-1) for z in Y6]; print(m,q,*[round(v) for v in y],round(100*dd(E)),round(len(T)/72),round(100*np.mean(T[:,3]>0)),flush=True)
