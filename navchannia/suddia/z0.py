from j8t import *; import jt, jz, sys
k=B(deep=1.,mixed=1.); b0=dict(blk=k,order=(0,2,1),**base); r=.02; h0=YH[2023]
def met(R):
    E,X,T=R; d=np.diff(np.log(E[::24])); T=np.array(T); y=[100*(E[min(YH[z+1]-h0,len(E))-1]/E[YH[z]-h0]-1) for z in range(2023,2027)]; w=[T[T[:,7]==i] for i in(0,2)]
    return y,100*(1-E/np.maximum.accumulate(E)).max(),d.mean()/d.std()*365**.5,[len(a) for a in w],[100*np.mean(a[:,3]>0) for a in w],[100*np.mean(a[:,3]/a[:,6]) for a in w],[a[:,3].max() for a in w]
def go(nm,**kw):
    by=kw.pop('by','hand'); R=jz.J(jv,ra=r,rb=r/2,rc=r/2,by=by,**{**b0,**kw}); y,dd,sh,n,wr,mn,_=met(R); print(f'{nm:42s}',' '.join(f'{v:+6.0f}%' for v in y),f'| DD {dd:3.0f}% Ш {sh:.2f} | ШІ {n[0]} +{wr[0]:.0f}% {mn[0]:+.3f} | суддя {n[1]} +{wr[1]:.0f}% {mn[1]:+.3f}',flush=True); return R
