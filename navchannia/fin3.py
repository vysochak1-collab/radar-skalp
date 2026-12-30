import os,sys; os.environ['X2']='1'; exec(open('t4.py').read().split("if __name__=='__main__':")[0]); import struct,gzip; from f3 import *; from f4 import *; from f4 import S2,U2
t0=time.time(); allm=np.flatnonzero(isM); allz=np.flatnonzero(~isM); st=int(3*len(allm)/2048); MS=[]
for g,(z,k) in enumerate(((np.zeros(0,int),1.),(allz,1.8))):
    for s in range(3):
        f=f'fin_n{g}{s}.pt'
        if os.path.exists(f): m=Big(NS,NU); m.load_state_dict(torch.load(f)); m.eval()
        else: m=tr_net(allm,z,31+s+10*g,int(st*k)); torch.save(m.state_dict(),f); print('мережа',g,s,round(time.time()-t0),flush=True)
        MS.append(m)
TS=[]
for g in(0,1):
    for s in(0,1):
        f=f'fin_t{g}{s}.txt'
        if os.path.exists(f): b=lgb.Booster(model_file=f)
        else: b=tr_lgb(sub(allm,900000,40+s) if g==0 else np.sort(np.r_[sub(allm,450000,40+s),sub(allz,650000,40+s)]),50+s+10*g); b.save_model(f); print('дерева',g,s,round(time.time()-t0),flush=True)
        TS.append(b)
X_=[np.load(f'ex_{k}.npz') for k in('A2','C2')]; wn=[1/(x['N'].std()*3) for x in X_ for _ in range(3)]; wt=[1/(x['T'].std()*2) for x in X_ for _ in range(2)]; e=np.abs(sum(n1(x['N'])+n1(x['T']) for x in X_)); th=[float(np.quantile(e,q)) for q in(.5,.8,.95,.98)]; print('ваги',wn,wt,'пороги',th)
os.makedirs('out',exist_ok=True); w4=lambda a:np.asarray(a,'>f4').tobytes(); w8=lambda v:np.asarray(v,'>f8').tobytes()
with open('out/rozum.bin','wb') as f:
    f.write(struct.pack('>iii',len(MS),NS,NU)+w4(th)+w4(wn))
    for m in MS:
        for n in('a','b','n1','n2','c1','c2','c3','f','e','o'): q=getattr(m,n); f.write(w4(q.weight.detach().numpy())); f.write(w4(q.bias.detach().numpy()))
    f.write(struct.pack('>i',len(TS))+w4(wt))
    for t in TS:
        J=t.dump_model()['tree_info']; f.write(struct.pack('>i',len(J)))
        for q in J:
            nodes=[];leaf=[]
            def go_(x):
                if 'split_feature' not in x: leaf.append(x['leaf_value']); return -len(leaf)
                i=len(nodes); nodes.append(None); assert x['decision_type']=='<=' and x['missing_type']=='None'; l=go_(x['left_child']); r=go_(x['right_child']); nodes[i]=(x['split_feature'],x['threshold'],l,r); return i
            go_(q['tree_structure']); f.write(struct.pack('>ii',len(nodes),len(leaf)))
            for a in nodes: f.write(struct.pack('>hdhh',*a))
            f.write(np.array(leaf,'>f8').tobytes())
def key(k):
    o=[]
    with torch.no_grad():
        for a in range(0,len(k),16384): x,z=get(k[a:a+16384]); o.append(np.round(MS[0].embed(x,z).numpy()*127).astype('i1'))
    return np.concatenate(o)
K=key(allm); o=np.argsort(d.h[allm],kind='stable'); mv=np.clip(d.y[allm,1],-32000,32000).round()
for p in(0,1):
    k=o[p::2]
    with open(f'out/pamiat{p+1}.bin','wb') as f: f.write(struct.pack('>ii',len(k),32)+d.c[allm][k].astype('i1').tobytes()+d.h[allm][k].astype('>u2').tobytes()+mv[k].astype('>i2').tobytes()+K[k].tobytes())
with open('out/svichky.bin','wb') as f:
    f.write(struct.pack('>i',20))
    for c in T20:
        X=np.load(D+f'mx_{c}.npy'); g_=np.flatnonzero(np.isfinite(X[:,3])); X=pd.DataFrame(X[g_[0]:g_[-1]+1,:4]).ffill().values; q=lambda v: np.clip(np.log(v/X[:,3])*1e4,-32000,32000).round().astype('>i2').tobytes(); f.write(struct.pack('>ii',int(g_[0]),len(X))+w4(X[:,3])+q(X[:,0])+q(X[:,1])+q(X[:,2]))
F={c:mexc(c) for c in T20}; a,b=NM-1631,NM-31; W={c:{k:v[a:b] for k,v in F[c].items()} for c in T20}; mk=Mk(W,a); full={c:F[c]['P'][:b] for c in T20}; wd=wid({c:dict(P=full[c]) for c in T20},0); bd=Day(full['BTC'],0)
with gzip.open('out/etalon.bin.gz','wb') as f:
    f.write(struct.pack('>ii',a,b-a)); dv=np.load(D+'dvol_BTC.npy')[a:b]; fg=np.load('fng16.npy')[OFF+a:OFF+b]; f.write(w8(dv)+w8(fg))
    for c in T20:
        v=W[c]; q=Day(full[c],0); k=q.di[-1]; lo=max(0,k-400); f.write(w8(v['P'][:,:5])+w8(v['spot'])+w8(v['mark'])+w8(v['idx'])+w8(v['fund'])+w8(v['met'])+struct.pack('>i',k-lo)+w8(q.H[lo:k])+w8(q.L[lo:k])+w8(q.C[lo:k]))
    for i,c in enumerate(T20):
        S,U,y,s=feats(W[c],mk,c=='BTC'); s2,u2=block2(full[c],full['BTC'],0,np.array([b-1]),wd,bd,sig(full[c])); x=np.r_[S[-1],s2[0],U[-1],u2[0]].astype('f4'); q=seq(W[c]['P'],W['BTC']['P'])[-1-4*np.arange(63,-1,-1)].T.astype('f4'); xt=torch.from_numpy(x[None]);qt=torch.from_numpy(q[None].copy()); xm,qm=flip(xt,qt)
        with torch.no_grad(): nn_=sum(w*((m(xt,qt)-m(xm,qm))/2).numpy()[0,5] for w,m in zip(wn,MS)); em_=np.round(MS[0].embed(xt,qt).numpy()[0]*127)
        t_=sum(w*(t.predict(x[None])-t.predict(xm.numpy()))[0]/2 for w,t in zip(wt,TS)); f.write(w8(x)+w8(q.ravel())+w8([nn_,t_,s[-1]])+w8(em_)); print(c,round(float(nn_),3),round(float(t_),3))
open('out/nazvy.txt','w').write('\n'.join(names)); print('ГОТОВО',len(o),round(time.time()-t0),flush=True)
