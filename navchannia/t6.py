import sys; sys.path.insert(0,'/home/claude/scalp/ai/v2'); sys.path.insert(0,'/home/claude/scalp/ai')
import numpy as np,torch,torch.nn as nn,time,json,lightgbm as lgb
import importlib; _a=sys.argv; sys.argv=['x']; from big import Big,PS,FS_; from lg import YB,cl; sys.argv=_a
from f3 import T20,NM,N16,OFF,V3
torch.set_num_threads(2); X2=__import__('os').environ.get('X2')=='1'; X5=__import__('os').environ.get('X5')=='1'; X3=__import__('os').environ.get('X3')=='1'; SD=tuple(map(int,__import__('os').environ.get('SD','1,2').split(','))); H=(1,4,12,24); names=json.load(open('/home/claude/scalp/ai/v2/names_mx.json')); names=names['S']+names['U']
class A: pass
d=A(); Z=np.load('m20.npz'); q=[np.load(f'z_{k}.npy',mmap_mode=None) for k in 'SUyscTh'.replace('T','')]
d.S=np.concatenate([Z['S'],q[0]]);d.U=np.concatenate([Z['U'],q[1]]);d.y=np.concatenate([Z['y'],q[2]]);d.s=np.concatenate([Z['s'],q[3]]);d.c=np.concatenate([Z['c'],q[4]+100]);d.h=np.concatenate([Z['h'],q[5]]); F20=Z['F'];Fz=np.load('z_F.npy'); del q
if X2: q=np.load('m20_2.npz'); d.S=np.c_[d.S,np.concatenate([q['S'],np.load('z_S2.npy')])]; d.U=np.c_[d.U,np.concatenate([q['U'],np.load('z_U2.npy')])]; from f4 import S2,U2; names=names[:150]+S2+names[150:]+U2; del q
if X3:
    q=np.load('m20_3.npz'); d.S=np.c_[d.S,np.concatenate([q['S'],np.load('z_S3.npy')])]; d.U=np.c_[d.U,np.concatenate([q['U'],np.load('z_U3.npy')])]; from f5 import S3,U3; names=names[:180]+S3+names[180:]+U3; del q
if X5:
    q=np.load('../v4/m20_5.npz')['S']; d.S=np.c_[d.S,np.concatenate([q,np.zeros((len(d.h)-len(q),q.shape[1]),'f2')])]; S5=json.load(open('../v4/names5.json')); names=names[:180]+S5+names[180:]; del q
NS,NU=d.S.shape[1],d.U.shape[1]
nm=len(Z['h']); isM=np.arange(len(d.h))<nm; Yn=np.clip(d.y/(d.s[:,None]*np.sqrt(H)),-4,4).astype('f4'); off=-4*np.arange(63,-1,-1)
def get(k):
    x=torch.from_numpy(np.concatenate([d.S[k],d.U[k]],1).astype('f4')); a=np.zeros((len(k),64,6),'f4'); m=k<nm
    for w,Fq,o,b in((m,F20,0,0),(~m,Fz,OFF,100)):
        if w.any(): j=(d.h[k[w]]+o)[:,None]+off; v=Fq[(d.c[k[w]]-b)[:,None],np.maximum(j,0)].astype('f4'); v[j<0]=0; a[w]=v
    return x,torch.from_numpy(a.transpose(0,2,1))
def flip(x,z): x=x.clone(); x[:,:NS]*=-1; return x,z[:,PS]*FS_
def mask(*p): return torch.tensor([n.startswith(p) for n in names])
GRP=[mask('OI'),mask('топ-','натовп','тейкери'),mask('фандинг'),mask('премія'),mask('спот'),mask('DVOL'),mask('страх')]
if X2:
    _n=np.array(names); _new=set(S2+U2); _r=torch.tensor([n in _new and n.startswith(('BTC ','монета','ширина 50д')) for n in names]); _l=torch.tensor([n in _new and n.startswith('ліквідації') for n in names]); GRP+=[_r,_r,_l]
    assert int(_r.sum())==13,int(_r.sum())
def tr_net(pm,pz,seed,steps,frac=.5,hl=None,T0=None,bs=2048,lr=1.5e-3,m=None):
    torch.manual_seed(seed); r=np.random.default_rng(seed); m=m or Big(NS,NU); op=torch.optim.AdamW(m.parameters(),lr=lr,weight_decay=.1); sc=torch.optim.lr_scheduler.OneCycleLR(op,lr,total_steps=steps+1); m.train()
    def cdf(p): 
        if hl is None or not len(p): return None
        w=.5**((T0-d.h[p])/(hl*8766.)); return np.cumsum(w)/w.sum()
    cm,cz=cdf(pm),cdf(pz); pick=lambda p,c,n: p[r.integers(0,len(p),n)] if c is None else p[np.minimum(np.searchsorted(c,r.random(n)),len(p)-1)]
    for _ in range(steps):
        nz=int(bs*frac) if len(pz) else 0; k=np.sort(np.r_[pick(pm,cm,bs-nz),pick(pz,cz,nz)] if nz else pick(pm,cm,bs)); x,z=get(k); y=torch.from_numpy(Yn[k]); f=torch.from_numpy(r.random(bs)<.5); x[f,:NS]*=-1; y=torch.where(f[:,None],-y,y); z[f]=z[f][:,PS]*FS_
        for g_ in GRP: w=torch.from_numpy(r.random(bs)<.15); x[w[:,None]&g_[None]]=0
        o=m(x,z); l=nn.functional.smooth_l1_loss(o[:,:4],y)+.3*nn.functional.binary_cross_entropy_with_logits(o[:,4:],(y>0).float()); op.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(m.parameters(),1.); op.step(); sc.step()
    m.eval(); return m
def p_net(m,te):
    o=[]
    with torch.no_grad():
        for a in range(0,len(te),16384): x,z=get(te[a:a+16384]); o.append(((m(x,z)-m(*flip(x,z)))/2).numpy()[:,5])
    return np.concatenate(o)
def tr_lgb(k,seed,rounds=400,leaves=31):
    r=np.random.default_rng(seed); X=np.concatenate([d.S[k],d.U[k]],1).astype('f4'); f=r.random(len(k))<.5; X[f,:NS]*=-1; y=Yn[k,1].copy(); y[f]*=-1
    return lgb.train(dict(objective='l2',learning_rate=.03,num_leaves=leaves,min_data_in_leaf=3000,feature_fraction=.3,bagging_fraction=.5,bagging_freq=1,lambda_l2=50,max_bin=63,num_threads=2,verbose=-1,seed=seed),lgb.Dataset(X,y,params=dict(max_bin=63)),rounds)
def p_lgb(m,te):
    o=[]
    for a in range(0,len(te),100000): x=np.concatenate([d.S[te[a:a+100000]],d.U[te[a:a+100000]]],1).astype('f4'); xm=x.copy(); xm[:,:NS]*=-1; o.append((m.predict(x,num_threads=2)-m.predict(xm,num_threads=2))/2)
    return np.concatenate(o)
def sub(k,n,seed): return k if len(k)<=n else np.sort(np.random.default_rng(seed).choice(k,n,replace=False))
Z7=[2,3,11,12,13,14,15]
def rep(tag,p,te,coins=None,qs=(0,.8,.95,.98)):
    y=d.y[te,1]; a=np.abs(p); wk=d.h[te]//168; yr=np.searchsorted([YB[q] for q in range(2022,2028)],d.h[te],'right')+2021; m=np.ones(len(p),bool) if coins is None else np.isin(d.c[te],coins); o=[]
    for q in qs: k=m&(a>=np.quantile(a[m],q)); g=np.sign(p[k])*y[k]; u,t=cl(g.astype('f8'),wk[k]); o.append(f"{100-100*q:.0f}%: {100*(g>0).mean():.1f}% {u:+.1f} t{t:+.1f} {[round(float(g[yr[k]==Y].mean()),1) for Y in range(2023,2027)]}")
    print(f'{tag} |',' | '.join(o),flush=True)
n1=lambda x:x/x.std()
def exam(tag,start,use200,seeds=SD,steps=None,hl=None,frac=.5,folds=1,save=True):
    z0=time.time(); Q=[];NN=[];TT=[]
    for Y in range(2023,2027):
        ed=np.linspace(YB[Y],YB[Y+1],folds+1).astype(int)
        for a,b in zip(ed[:-1],ed[1:]):
            te=np.flatnonzero(isM&(d.h>=a)&(d.h<b)); 
            if not len(te): continue
            pm=np.flatnonzero(isM&(d.h<a-25)); pz=np.flatnonzero(~isM&(d.h<a-25)&(d.h>=start)) if use200 else np.zeros(0,int); st=steps or (int(3*len(pm)/2048) if not use200 else int(1.8*3*len(pm)/2048))
            NN.append(np.mean([p_net(tr_net(pm,pz,s,st,frac,hl,a),te) for s in seeds],0)); TT.append(np.mean([p_lgb(tr_lgb(np.sort(np.r_[sub(pm,450000,s),sub(pz,650000,s)]) if use200 else sub(pm,900000,s),s),te) for s in seeds],0)); Q.append(te)
    Q=np.concatenate(Q);NN=np.concatenate(NN);TT=np.concatenate(TT); rep(tag+' мережа',NN,Q); rep(tag+' дерева',TT,Q); e=n1(NN)+n1(TT); rep(tag+' РАЗОМ 20',e,Q); rep(tag+' РАЗОМ 7',e,Q,Z7); print('   сек',round(time.time()-z0),flush=True)
    if save: np.savez(f'ex_{tag}{"5" if X5 else "3" if X3 else "2" if X2 else ""}{"" if SD==(1,2) else "s"}.npz',Q=Q,N=NN,T=TT)
S17=-(OFF)
if __name__=='__main__':
    for w in sys.argv[1:]:
        if w=='A': exam('A',0,False)
        if w=='B': exam('B',0,True)
        if w=='C': exam('C',S17,True)
        if w=='R': exam('R',S17,True,hl=1.5)
