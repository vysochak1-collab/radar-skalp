from j8t import *; import jt
k=B(deep=1.,mixed=1.); b0=dict(blk=k,**base); h0=YH[2023]; Q0=Q15.copy(); QS={}
for m in(14,24,34,44,54): 
    idx=np.arange(CL0.shape[1])*12+11+(m+1)//5; ok_=idx<P.shape[1]; q=np.full_like(CL0,np.nan); q[:,ok_]=P[:,idx[ok_],3]; QS[m]=pd.DataFrame(q.T).ffill().values.T.copy()
JV={q:jev(M,q,E_,V_,YR_) for q in(.96,.97,.98)}; dd=lambda E:(1-E/np.maximum.accumulate(E)).max(); yr=lambda E,y:E[min(YH[y+1]-h0,len(E))-1]/E[YH[y]-h0]
print('стійкість: 15 варіантів (запізнення 15–55 хв × поріг судді), ризик 3%: медіана по роках')
V={'без межі':dict(),'2: ШІ→пробої→суддя':dict(tot=2,order=(0,1,2)),'2: ШІ→суддя→пробої':dict(tot=2,order=(0,2,1)),'2: суддя→пробої→ШІ':dict(tot=2,order=(2,1,0)),'2: пробої→суддя→ШІ':dict(tot=2,order=(1,2,0)),'2: лише ШІ':dict(tot=2,only=1),'3: ШІ→суддя→пробої':dict(tot=3,order=(0,2,1)),'4: ШІ→суддя→пробої':dict(tot=4,order=(0,2,1))}
for n,kw in V.items():
    kw=dict(kw); on=kw.pop('only',0); L=[]
    for m in QS:
        jt.Q15=QS[m]
        for q in JV: E=J(JV[q],ra=.03,rb=0 if on else .015,rc=0 if on else .015,**{**b0,**kw})[0]; r=np.diff(np.log(E[::24])); L.append([yr(E,y)-1 for y in range(2023,2027)]+[dd(E),r.mean()/r.std()*365**.5,E[-1]])
    L=np.array(L); print(f'{n:22s}',' '.join(f'{x:+.0%}' for x in np.median(L[:,:4],0)),f'просадка {np.median(L[:,4]):.0%} (гірша {L[:,4].max():.0%}) Шарп {np.median(L[:,5]):.2f} [{L[:,5].min():.2f}–{L[:,5].max():.2f}] ×{np.median(L[:,6]):.0f}',flush=True)
jt.Q15=Q0
