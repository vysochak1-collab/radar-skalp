import os,sys; os.environ['X2']='1'; exec(open('t4.py').read().split("if __name__=='__main__':")[0])
import datetime as D
yb=lambda y:int((D.datetime(y,1,1)-D.datetime(2021,1,1)).total_seconds()//3600)
E0=np.zeros(0,int); isZ=~isM; T20c=None
for tag,Y in(('C',2021),('C',2022),('A',2022)):
    z0=time.time(); a,b=yb(Y),yb(Y+1); te=np.flatnonzero(isM&(d.h>=a)&(d.h<b)); pm=np.flatnonzero(isM&(d.h<a-25)); pz=np.flatnonzero(isZ&(d.h<a-25)) if tag=='C' else E0
    if Y==2021: k1,k2,st=pz,E0,600; cal=np.flatnonzero(isZ&(d.h>=0)&(d.h<1600))      # лише архів 2016–2020; поріг — з перших тижнів 2021 до початку торгівлі
    else: k1,k2,st=pm,pz,int((1.8 if len(pz) else 1)*3*len(pm)/2048); cal=E0
    N=Nc=T=Tc=0
    for s in(1,2):
        m=tr_net(k1,k2,s,st,.5 if len(k2) else 0,None,a); N=N+p_net(m,te)/2; Nc=Nc+(p_net(m,cal)/2 if len(cal) else 0); l=tr_lgb(np.sort(np.r_[sub(pm,450000,s),sub(pz,650000,s)]) if len(pz) else sub(pm,900000,s),s); T=T+p_lgb(l,te)/2; Tc=Tc+(p_lgb(l,cal)/2 if len(cal) else 0)
    np.savez(f'e21_{tag}_{Y}.npz',N=N,T=T,Nc=Nc,Tc=Tc,h=d.h[te],c=d.c[te],s=d.s[te]); y=d.y[te,1]; e=n1(N)+n1(T); k=abs(e)>=np.quantile(abs(e),.95); g=np.sign(e)*y; print(tag,Y,'навч.',len(pm),len(pz),'перевірка',len(te),'монет',len(set(d.c[te])),f'усі {100*(g>0).mean():.1f}% {g.mean():+.1f}бп | топ5% {100*(g[k]>0).mean():.1f}% {g[k].mean():+.1f}бп','std',N.std(),T.std(),round(time.time()-z0),'с',flush=True)
