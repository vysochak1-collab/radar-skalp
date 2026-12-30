"""Остання модель судді на всіх даних і запис у додаток."""
import sys,struct; from o2 import *
def pack(B,limit,consent,strength,path):
    o=[struct.pack('>ii',len(NM)+3,len(B)),struct.pack('>ddd',limit,consent,strength)]; T=[t['tree_structure'] for b in B for t in b.dump_model()['tree_info']]; o.append(struct.pack('>i',len(T)))
    for t in T:
        nodes=[];leaf={}
        def walk(x):
            if 'leaf_index' in x or 'split_feature' not in x: leaf[x.get('leaf_index',0)]=x['leaf_value']; return -x.get('leaf_index',0)-1
            i=len(nodes); nodes.append(None); l=walk(x['left_child']); r=walk(x['right_child']); assert x['decision_type']=='<='; mt=x['missing_type']; assert mt in('None','NaN'),mt; k=0 if mt=='None' else 2 if x['default_left'] else 1; nodes[i]=struct.pack('>hdbhhf',x['split_feature'],x['threshold'],k,l,r,x['internal_value']); return i
        walk(t); assert len(leaf)==len(nodes)+1; o+=[struct.pack('>i',len(nodes)),*nodes,struct.pack(f'>{len(leaf)}d',*[leaf[i] for i in range(len(leaf))])]
    open(path,'wb').write(b''.join(o)); print(path,sum(map(len,o)),'байт, дерев',len(T))
def final(seeds,tk):
    global YR; import g2; B=[]
    for sd in range(seeds):
        rng=np.random.default_rng(9000+sd); keep=E[-1]-4800; c=rng.integers(0,nc,2_000_000)
        t1=np.searchsorted(E,keep); t=rng.integers(0,t1,len(c));s=rng.integers(0,2,len(c));a=rng.integers(0,5,len(c)); o=np.lexsort((t,c)); c,t,s,a=c[o],t[o],s[o],a[o]; r=np.full(len(c),np.nan)
        for k in range(nc): m=c==k; r[m]=np.asarray(Y[k])[t[m],s[m],a[m],tk]
        q=np.where(~np.isnan(r))[0]; q=rng.permutation(q)[:600000]; c,t,s,a,r=(z[q] for z in(c,t,s,a,r)); rr=np.clip(r-cost(c,V[c,t]*STP[a]),-3,TKS[tk]); b=lgb.train({**PR,'seed':sd},lgb.Dataset(drop(feat(c,t,s,a),rng),rr),350); b.save_model(f'fin_{sd}.txt'); B.append(b); print('зерно',sd,flush=True)
    return B
