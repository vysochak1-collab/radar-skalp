import sys; sys.path.insert(0,'/home/claude/scalp/ai/v2'); from lg import *
import torch,torch.nn as nn
torch.set_num_threads(2); g=nn.functional.gelu
class Big(nn.Module):
    """Більша мережа: 190 показників + сирі 64 чотиригодинні та 48 годинних свічок."""
    def __init__(s,ns,nu,w=384,emb=32,dr=.35,seq=True):
        super().__init__(); s.seq=seq; s.a=nn.Linear(ns+nu,w); s.b=nn.Linear(w,w); s.n1=nn.LayerNorm(w); s.n2=nn.LayerNorm(w); s.d=nn.Dropout(dr); s.di=nn.Dropout(.1)
        if seq: s.c1=nn.Conv1d(6,32,4,stride=2); s.c2=nn.Conv1d(32,48,4,stride=2); s.c3=nn.Conv1d(48,64,4,stride=2); s.f=nn.Linear(384,96)
        s.e=nn.Linear(w+(96 if seq else 0),emb); s.o=nn.Linear(emb,8)
    def embed(s,x,q=None):
        z=s.n1(g(s.a(s.di(x)))); z=z+s.d(g(s.b(z))); z=s.n2(z)
        if s.seq: z=torch.cat([z,s.d(g(s.f(g(s.c3(g(s.c2(g(s.c1(q)))))).flatten(1))))],1)
        return torch.tanh(s.e(s.d(z)))
    def forward(s,x,q=None): return s.o(s.embed(x,q))
from feat import base,N; from data import chans,bars
import pandas as pd
def seqs(src='mx'):
    out=[]; b=base('BTC',src)
    def b4(X,of): Y=X[of:]; m=len(Y)//4; Y=Y[:m*4].reshape(m,4,-1); v=Y[:,:,4].sum(1); return np.c_[Y[:,0,0],Y[:,:,1].max(1),Y[:,:,2].min(1),Y[:,-1,3],v,v/2],np.isfinite(Y[:,:,3]).all(1),of+np.arange(m)*4+3
    for c in COINS:
        X=base(c,src); F=np.zeros((N,6),'f2')
        for of in range(4): bb,_,e=b4(b,of); B,ok,e=b4(X,of); f,_,_=chans(B,ok,bb); F[e]=np.nan_to_num(f[:,[0,1,2,3,4,6]])
        out.append(F)
    return np.concatenate(out)          # індекс = монета*N + година
PS=[0,2,1,3,4,5]; FS_=torch.tensor([-1,-1,-1,-1,1,-1.])[None,:,None]
class Feed:
    def __init__(s,d,Fq): s.d=d; s.F=Fq; s.off=(-4*np.arange(63,-1,-1))[None]; s.ns=d.S.shape[1]
    def get(s,k,seq=True):
        x=torch.from_numpy(np.nan_to_num(np.concatenate([s.d.S[k],s.d.U[k]],1).astype('f4'))); q=torch.from_numpy(s.F[(s.d.c[k].astype(int)*N+s.d.h[k])[:,None]+s.off].astype('f4').transpose(0,2,1)) if seq else None; return x,q
    def flip(s,x,q): x=x.clone(); x[:,:s.ns]*=-1; return x,(None if q is None else q[:,PS]*FS_)
HZ=(0,1,2,3)
def trainB(fd,tr,seed,ep=3,bs=2048,lr=1.5e-3,wd=.1,seq=True,groups=None,**k):
    d=fd.d; torch.manual_seed(seed); r=np.random.default_rng(seed); m=Big(d.S.shape[1],d.U.shape[1],seq=seq,**k); st=int(ep*len(tr)/bs); op=torch.optim.AdamW(m.parameters(),lr=lr,weight_decay=wd); sc=torch.optim.lr_scheduler.OneCycleLR(op,lr,total_steps=st+1); Yn=np.clip(d.y/(d.s[:,None]*np.sqrt(H)),-4,4).astype('f4')
    for q in range(st):
        j=np.sort(r.choice(tr,bs)); x,z=fd.get(j,seq); y=torch.from_numpy(Yn[j]); f=torch.from_numpy(r.random(bs)<.5); x[f,:fd.ns]*=-1; y=torch.where(f[:,None],-y,y)
        if seq: z[f]=z[f][:,PS]*FS_
        if groups:      # випадково гасимо ціле джерело: ШІ має працювати й без нього
            for gr in groups:
                w=torch.from_numpy(r.random(bs)<.15); x[w[:,None]&gr[None]]=0
        o=m(x,z); l=nn.functional.smooth_l1_loss(o[:,:4],y)+.3*nn.functional.binary_cross_entropy_with_logits(o[:,4:],(y>0).float()); op.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(m.parameters(),1.); op.step(); sc.step()
    m.eval(); return m
def predB(m,fd,te,seq=True,bs=16384):
    o=[]
    with torch.no_grad():
        for a in range(0,len(te),bs): x,z=fd.get(te[a:a+bs],seq); xm,zm=fd.flip(x,z); o.append(((m(x,z)-m(xm,zm))/2).numpy())
    return np.concatenate(o)
def walkB(fd,seeds,tag,save=None,**k):
    d=fd.d; Q=[];O=[]; z=time.time()
    for Y in range(2023,2027):
        tr=np.flatnonzero(d.h<YB[Y]-25); te=np.flatnonzero((d.h>=YB[Y])&(d.h<YB[Y+1])); O.append(np.mean([predB(trainB(fd,tr,s,**k),fd,te,k.get('seq',True)) for s in seeds],0)); Q.append(te)
    Q=np.concatenate(Q);O=np.concatenate(O)
    for hi in(1,): rep(tag,O[:,4+hi],d,Q,hi)
    print('  сек',round(time.time()-z),flush=True)
    if save: np.savez(save,Q=Q,O=O)
    return Q,O
if __name__=='__main__':
    d=load('mx'); fd=Feed(d,seqs()); L=np.load('lg_mx.npz')
    for tag,k in(('велика: показники+свічки',dict()),('лише показники',dict(seq=False)),('ще більша w=768',dict(w=768,dr=.45))):
        Q,O=walkB(fd,(1,2),tag,save=f'big_{len(tag)}.npz',**k); assert (Q==L['Q']).all(); p=O[:,5]/O[:,5].std()+L['O']/L['O'].std(); rep('   + дерева',p,d,Q)
