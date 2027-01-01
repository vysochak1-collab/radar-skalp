from z0 import *
for m in(0,1,2,3,4):
    for q in(.005,.01,.015,.02,.03,.04,.05):
        E,X,T=jz.J(jv,ra=q,rb=q/2,rc=q/2,by='hand',**{**b0,'tot':m or 99}); T=np.array(T); y=[100*(E[min(YH[z+1]-h0,len(E))-1]/E[YH[z]-h0]-1) for z in(2025,2026)]; print(m,q,*[round(v) for v in y],round(100*(1-E/np.maximum.accumulate(E)).max()),round(len(T)/48),round(100*np.mean(T[:,3]>0)),flush=True)
