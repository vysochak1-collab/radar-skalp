from sim import *; import json
O=run(hold=4); show('база: стоп 2σ, 4 год',O,2)
Z=np.load('/home/claude/scalp/ai/v3/m20.npz'); q2=np.load('/home/claude/scalp/ai/v3/m20_2.npz'); q3=np.load('/home/claude/scalp/ai/v3/m20_3.npz')
import os; os.environ['X2']='1'
nm=json.load(open('/home/claude/scalp/ai/v2/names_mx.json')); 
from f4 import S2,U2; from f5 import S3,U3
key={(h,c):i for i,(h,c) in enumerate(zip(Z['h'],Z['c']))}; ix=np.array([key[(int(o[2]),int(o[3]))] for o in O]); sd=O[:,4]
Xs=np.c_[Z['S'][ix],q2['S'][ix],q3['S'][ix]].astype('f8')*sd[:,None]; Xu=np.c_[Z['U'][ix],q2['U'][ix],q3['U'][ix]].astype('f8'); names=[n+' (за угодою)' for n in nm['S']+S2+S3]+nm['U']+U2+U3; X=np.c_[Xs,Xu,O[:,5],sd]; names+=['сила сигналу','бік LONG']
np.savez('win.npz',X=X,O=O); json.dump(names,open('win.json','w'),ensure_ascii=False)
w=O[:,0]>0; h=O[:,2].astype(int); wk=h//168; early=h<YH[2025]; r=O[:,0]/O[:,1]; print('прибуткових',w.sum(),'збиткових',(~w).sum())
res=[]
for j,n in enumerate(names):
    x=X[:,j]; 
    if x.std()<1e-6: continue
    k=np.argsort(np.argsort(x))/len(x)-.5; t=[]
    for m in(early,~early): v=(k[m]*12**.5)*((r[m]-r[m].mean())/r[m].std()); t.append(cl(v,wk[m]))
    if t[0][0]*t[1][0]>0: res.append((min(abs(t[0][1]),abs(t[1][1])),n,t[0][0],t[0][1],t[1][0],t[1][1],x[w].mean(),x[~w].mean()))
res.sort(reverse=True)
for a in res[:22]: print(f'{a[1]:42s} кор. 23–24 {a[2]:+.3f} (t{a[3]:+.1f}), 25–26 {a[4]:+.3f} (t{a[5]:+.1f}); прибуткові {a[6]:+.2f}, збиткові {a[7]:+.2f}')
print('--- усередині угоди (σ за 4 год)'); 
for a,b in((w,'прибуткові'),(~w,'збиткові')): print(b,'найбільший мінус: медіана',np.round(np.median(O[a,9]),2),'90%:',np.round(np.quantile(O[a,9],.1),2),'найбільший плюс: медіана',np.round(np.median(O[a,8]),2),'90%',np.round(np.quantile(O[a,8],.9),2),'результат',round(1e4*O[a,0].mean(),0),'бп')
# що видно за першу годину
f=[]
for o in O: c=int(o[3]); e=(int(o[2])+1)*12-1; f.append([o[4]*(P[c,e+k,3]/P[c,e,3]-1)/o[1] for k in(3,6,12)])
f=np.array(f); tot=np.array([o[4]*(P[int(o[3]),(int(o[2])+1)*12-1+48,3]/P[int(o[3]),(int(o[2])+1)*12-1,3]-1)/o[1] if (int(o[2])+1)*12+48<P.shape[1] else np.nan for o in O])
for k,n in enumerate(('15 хв','30 хв','1 год')):
    for lo,hi in((-9,-.5),(-.5,-.2),(-.2,0),(0,.2),(.2,.5),(.5,9)): m=(f[:,k]>=lo)&(f[:,k]<hi)&np.isfinite(tot); rest=(tot-f[:,k])[m]; print(f'після {n} рух {lo}…{hi}σ: {m.sum()} угод, фінал у плюс {100*(tot[m]>0).mean():.0f}%, ДАЛІ в середньому {rest.mean():+.3f}σ')
for n,g in(('монета',[(T20[c],O[:,3]==c) for c in range(20)]),('бік',[('LONG',sd>0),('SHORT',sd<0)])):
    print(n,'; '.join(f'{a} {m.sum()} {1e4*O[m&early,0].mean():+.0f}/{1e4*O[m&~early,0].mean():+.0f}' for a,m in g if m.sum()>10))
