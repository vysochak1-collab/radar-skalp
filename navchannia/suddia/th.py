from j8 import *; k=B(deep=1.,mixed=1.); b0=dict(blk=k,**base)
print('пороги за роками',[round(float(np.nanquantile(M[:,YR_==y],.97)),2) for y in range(2023,2027)])
for L in(.4,.45,.5,.55,.6,.7,.8): j2=jev(M,.0,E_,V_,YR_) if 0 else None; m=np.where((YR_>=2023))[0]; c,t,s,a=np.where(M[:,m]>=L); t=m[t]; h=(E_[t]+1)//12-1; ok_=h<SH-2; c,t,s,a,h=(q[ok_] for q in(c,t,s,a,h)); sd=1.-2*s; e=np.c_[h,c,sd,CL0[c,h]*(1-sd*V_[c,t]*np.array([.35,.6,1.,1.7,3.])[a]),M[c,t,s,a]].astype('f8'); e=e[np.isfinite(e).all(1)]; e=e[np.lexsort((-e[:,4],e[:,0]))]; rep3(f'сталий поріг {L}',J(e,**b0))
