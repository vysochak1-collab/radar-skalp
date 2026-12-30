import sys; sys.path.insert(0,'/home/claude/scalp/ai'); sys.path.insert(0,'/home/claude/scalp/ai/v2')
import numpy as np,json,time,lightgbm as lgb
from data import COINS,G0
from knn import cl
YB={y:int((np.datetime64(f'{y}')-np.datetime64('2021')).astype(int))*0+int((np.datetime64(f'{y}-01-01T00')-np.datetime64('2021-01-01T00')).astype('timedelta64[h]').astype(int)) for y in range(2021,2028)}
class DS: pass
def load(src,step=1,mina=1600):
    A=[[],[],[],[],[],[]]
    for i,c in enumerate(COINS):
        Z=np.load(f'/home/claude/scalp/ai/v2/f_{src}_{c}.npz'); S,U,y,s=Z['S'],Z['U'],Z['y'],Z['s']; ok=np.isfinite(y).all(1)&np.isfinite(s); j0=np.flatnonzero(np.isfinite(s))[0]; ok[:j0+mina]=0; j=np.flatnonzero(ok); j=j[j%step==0]
        for a,x in zip(A,(S[j],U[j],y[j],s[j],np.full(len(j),i,'i2'),j)): a.append(x)
    d=DS(); d.S,d.U,d.y,d.s,d.c,d.h=[np.concatenate(a) for a in A]; d.n=json.load(open(f'/home/claude/scalp/ai/v2/names_{src}.json')); return d
H=(1,4,12,24)
def rep(tag,p,d,te,hi=1,qs=(0,.8,.95,.99),coins=None):
    y=d.y[te,hi]; a=np.abs(p); wk=d.h[te]//168; yr=np.searchsorted([YB[q] for q in range(2022,2028)],d.h[te],'right')+2021; o=[]; m=np.ones(len(p),bool) if coins is None else np.isin(d.c[te],coins)
    for q in qs: k=m&(a>=np.quantile(a[m],q)); g=np.sign(p[k])*y[k]; u,t=cl(g.astype('f8'),wk[k]); o.append(f"{100-100*q:.0f}%: {100*(g>0).mean():.1f}% {u:+.1f} t{t:+.1f} {[round(float(g[yr[k]==Y].mean()),1) for Y in range(2023,2027) if (yr[k]==Y).any()]}")
    print(f'{tag} {H[hi]}г |',' | '.join(o),flush=True)
def fit(d,tr,cs,cu,hi,rounds=300,seed=0,leaves=31,lr=.03):
    y=np.clip(d.y[tr,hi]/(d.s[tr]*np.sqrt(H[hi])),-4,4); Xs=d.S[tr][:,cs].astype('f4'); Xu=d.U[tr][:,cu].astype('f4'); X=np.concatenate([np.c_[Xs,Xu],np.c_[-Xs,Xu]]); yy=np.r_[y,-y]; del Xs,Xu
    D=lgb.Dataset(X,yy,params=dict(max_bin=63),free_raw_data=True)
    return lgb.train(dict(objective='l2',learning_rate=lr,num_leaves=leaves,min_data_in_leaf=3000,feature_fraction=.3,bagging_fraction=.4,bagging_freq=1,lambda_l2=50,max_bin=63,num_threads=2,verbose=-1,seed=seed),D,rounds)
def pred(m,d,te,cs,cu):
    o=[]
    for a in range(0,len(te),100000): k=te[a:a+100000]; s=d.S[k][:,cs].astype('f4'); u=d.U[k][:,cu].astype('f4'); o.append((m.predict(np.c_[s,u],num_threads=2)-m.predict(np.c_[-s,u],num_threads=2))/2)
    return np.concatenate(o)
def walk(d,cs,cu,hi=1,tag='',trs=2,**k):
    Q=[];O=[];ms=[]
    for Y in range(2023,2027):
        tr=np.flatnonzero((d.h<YB[Y]-25)&(d.h%trs==0)); te=np.flatnonzero((d.h>=YB[Y])&(d.h<YB[Y+1])); m=fit(d,tr,cs,cu,hi,**k); O.append(pred(m,d,te,cs,cu)); Q.append(te); ms.append(m)
    Q=np.concatenate(Q);O=np.concatenate(O); rep(tag,O,d,Q,hi); return Q,O,ms
GR={'графік: індикатори':lambda n: n.rsplit(' ',1)[-1] in('1г','4г','1д') and n.split(' ')[0] in __import__('feat').IS+__import__('feat').IU,'OI':lambda n:n.startswith('OI'),'лонги/шорти':lambda n:n.split(' ')[0] in('топ-рахунки','топ-позиції','натовп','тейкери'),'фандинг/премія':lambda n:n.startswith(('фандинг','премія')),'спот/дельта':lambda n:n.startswith(('спот','дельта')),'DVOL/страх':lambda n:n.startswith(('DVOL','страх')),'ринок':lambda n:n.startswith(('BTC','ETH','ринок','відносно',"зв'язок")),'час':lambda n:n.split(' ')[0] in('год','день')}
if __name__=='__main__':
    src=sys.argv[1]; d=load(src); print(src,d.S.shape); aS=np.arange(d.S.shape[1]); aU=np.arange(d.U.shape[1]); z=time.time()
    Q,O,ms=walk(d,aS,aU,tag='УСЕ'); print('сек',round(time.time()-z)); np.savez(f'lg_{src}.npz',Q=Q,O=O)
    im=np.sum([m.feature_importance('gain') for m in ms],0); N_=d.n['S']+d.n['U']; print([(N_[i],round(100*im[i]/im.sum(),1)) for i in np.argsort(-im)[:25]])
    for g,f in GR.items():
        cs=[i for i,n in enumerate(d.n['S']) if not f(n)]; cu=[i for i,n in enumerate(d.n['U']) if not f(n)]; walk(d,cs,cu,tag=f'без «{g}» ({d.S.shape[1]+d.U.shape[1]-len(cs)-len(cu)})')
