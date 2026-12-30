from j8 import *; k=B(deep=1.,mixed=1.); b0=dict(blk=k,**base)
rep3('2.0 підсумок, ризик 1%',J(jv,**b0)); rep3('витрати ×2',J(jv,slip=2*SLIP,feek=2.,**b0)); rep3('цілодобово без запізнення',J(jv,by='24',**b0))
Q0=Q15.copy(); import j
for m in(30,45,59): 
    idx=np.arange(CL0.shape[1])*12+11+m//5; ok_=idx<P.shape[1]; q=np.full_like(CL0,np.nan); q[:,ok_]=P[:,idx[ok_],3]; j.Q15=pd.DataFrame(q.T).ffill().values.T.copy(); rep3(f'запізнення {m} хв',J(jv,**b0))
j.Q15=Q0
Em,Xx,T=J(jv,**b0); T=np.array(T); print('угод на день',len(T)/1450,'за джерелами плюс/сер R'); 
for s,n,d in((2,'суддя',.005),(1,'пробої',.005),(0,'прогноз',.01)): w=T[T[:,7]==s]; r=w[:,3]/w[:,6]/d; print(n,len(w),f'{(r>0).mean():.0%} плюс {r[r>0].mean():+.2f}R мінус {r[r<=0].mean():+.2f}R середнє {r.mean():+.3f}R сума % {100*(w[:,3]/w[:,6]).sum():.0f}, годин {np.median(w[:,4]):.0f}, на місяць {len(w)/48:.0f}')
w=pd.Series(T[T[:,7]==2][:,3]/T[T[:,7]==2][:,6]).groupby(T[T[:,7]==2][:,1]).sum(); best=w.nlargest(3).index; jj=jv[~np.isin(jv[:,1],best)]; rep3('суддя без 3 найкращих монет',J(jj,**b0))
rng=np.random.default_rng(3); L=[]
for z in range(20): j2=jv.copy(); j2[:,0]=YH[2023]+(j2[:,0]-YH[2023]+rng.integers(500,34000))%(SH-3-YH[2023]); h=j2[:,0].astype(int);c=j2[:,1].astype(int); d=abs(jv[:,3]/CL0[c,jv[:,0].astype(int)]-1); j2[:,3]=CL0[c,h]*(1-j2[:,2]*d); j2=j2[np.isfinite(j2[:,3])]; j2=j2[np.lexsort((-j2[:,4],j2[:,0]))]; E,_,_=J(j2,ra=0,rb=0,takeC=5.); r=np.diff(np.log(E[::24])); L.append(r.mean()/r.std()*365**.5)
print('суддя, зсунутий у часі (20 разів): Шарп',np.round(np.percentile(L,[5,50,95]),2)); rep3('суддя сам, справжній',J(jv,ra=0,rb=0,takeC=5.))
if os.path.exists('noOI.npy'): N=np.load('noOI.npy'); jn=jev(N,.97,E_,V_,YR_); bb=dict(base); bb['Se']=ai(np.nanmax(N,3),.3); rep3('без відкритого інтересу Binance',J(jn,blk=k,**bb))
