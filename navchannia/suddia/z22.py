from z21 import *
Dt=lambda h:(pd.Timestamp('2021-01-01')+pd.Timedelta(hours=int(h)+1)).strftime('%d.%m.%Y')
def brief(nm,R):
    E=R[0]; print(f'{nm:44s}',' '.join(f'{z}: {100*(at(E,z+1)/at(E,z)-1):+.0f}%/{100*dd(E[YH[z]-h1:min(YH[z+1]-h1,len(E))]):.0f}' for z in Y6),f'| DD {dd(E):.0%} | ${1000*E[-1]:,.0f}',flush=True)
R=run(.02); E=R[0]; T=np.array(R[2]); print('перша угода',Dt(T[:,0].min()-T[np.argmin(T[:,0]),4]))
pk=np.maximum.accumulate(E); u=1-E/pk; i=int(u.argmax()); a=int(E[:i+1].argmax()); b=i+int(np.argmax(E[i:]>=E[a])); print('найгірша просадка: вершина',Dt(a),'дно',Dt(i),'відновлення',Dt(b),f'{(b-a)/24:.0f} днів')
m=[E[min(mh[k+1],len(E)-1)]/E[min(mh[k],len(E)-1)]-1 for k in range(72)]; print('2022 по місяцях',[f'{100*x:+.0f}' for x in m[12:24]],'найдовша серія мінусових',max(len(s) for s in ''.join('-' if x<0 else '+' for x in m).split('+')))
V={'зараз 2%':dict(),'ковзання вдвічі більше':dict(slip=jz.SLIP*2),'ковзання ×2 і комісії ×2':dict(slip=jz.SLIP*2,feek=2.)}
for n,z in V.items(): brief(n,run(.02,**z))
b2=blk.copy(); b2[:SH][R21==4,1]=0; brief('SHORT дозволено й у глибокому ведмедю',run(.02,blk=b2)); b3=np.zeros_like(blk); brief('без правил ринку взагалі',run(.02,blk=b3))
brief('без згоди судді для ШІ',run(.02,Se=S21)); brief('лише ШІ',jz.J(jv21,ra=.02,rb=0,rc=0,**kw)); brief('ШІ+суддя без пробоїв',jz.J(jv21,ra=.02,rb=0,rc=.01,**kw)); brief('лише пробої+суддя',jz.J(jv21,ra=0,rb=.01,rc=.01,**kw))
Q0=jz.Q15.copy()
for mn in(30,55): idx=np.arange(CL0.shape[1])*12+11+mn//5; ok=idx<P.shape[1]; q=np.full_like(CL0,np.nan); q[:,ok]=P[:,idx[ok],3]; jz.Q15=pd.DataFrame(q.T).ffill().values.T.copy(); brief(f'запізнення {mn} хв',run(.02))
jz.Q15=Q0
for r in(.01,.015,.02,.03):
    E=run(r)[0]; w=np.diff(np.log(E[::168])); rng=np.random.default_rng(0)
    for nm,x in(('як на історії',w),('перевага вдвічі менша',w-w.mean()/2)): j=rng.integers(0,len(x)-3,(4000,13)); z=np.stack([x[j+q] for q in range(4)],2).reshape(4000,52); c=np.c_[np.ones(4000),np.exp(np.cumsum(z,1))]; D_=(1-c/np.maximum.accumulate(c,1)).max(1); print(f'{r:.1%} {nm}: рік погані 10% {c[:,-1].__array__()[np.argsort(c[:,-1])[400]]*1000:.0f}, середина {1000*np.median(c[:,-1]):.0f}, DD середина {np.median(D_):.0%}, гірші 10% {np.quantile(D_,.9):.0%}, рік у мінус {np.mean(c[:,-1]<1):.0%}')
