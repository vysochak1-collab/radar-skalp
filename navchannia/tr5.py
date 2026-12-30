import os,sys; os.environ['X2']='1'; os.environ['X3']='1'; exec(open('t5.py').read().split("if __name__=='__main__':")[0])
G2={'4г':[n for n in S3+U3 if n.endswith('4г')],'день':[n for n in S3+U3 if n.endswith('1д')],'тиждень':[n for n in S3+U3 if n.endswith('1т') or 'тиж' in n],'місяць':[n for n in S3 if 'місяц' in n],'рік':[n for n in S3 if 'рік' in n or 'року' in n],'збіг':[n for n in S3+U3 if 'періоди' in n or 'збіг' in n]}
ix={k:[180+S3.index(n) if n in S3 else NS+54+U3.index(n) for n in v] for k,v in G2.items()}; allx=set(sum(ix.values(),[])); assert len(allx)==28,len(allx)
def run(tag,use,mode='A',seeds=(1,2),hl=None):
    drop=np.array(sorted(allx-set(sum((ix[k] for k in use),[]))),int); Q=[];TT=[]
    for Y in range(2023,2027):
        te=np.flatnonzero(isM&(d.h>=YB[Y])&(d.h<YB[Y+1])); pm=np.flatnonzero(isM&(d.h<YB[Y]-25)); pz=np.flatnonzero(~isM&(d.h<YB[Y]-25)); p=0
        for s in seeds:
            k=sub(pm,900000,s) if mode=='A' else np.sort(np.r_[sub(pm,450000,s),sub(pz,650000,s)]); r=np.random.default_rng(s); X=np.concatenate([d.S[k],d.U[k]],1).astype('f4'); X[:,drop]=0; f=r.random(len(k))<.5; X[f,:NS]*=-1; y=Yn[k,1].copy(); y[f]*=-1; w=None if hl is None else .5**((YB[Y]-d.h[k])/(hl*8766.))
            m=lgb.train(dict(objective='l2',learning_rate=.03,num_leaves=31,min_data_in_leaf=3000,feature_fraction=.3,bagging_fraction=.5,bagging_freq=1,lambda_l2=50,max_bin=63,num_threads=2,verbose=-1,seed=s),lgb.Dataset(X,y,weight=w,params=dict(max_bin=63)),400); del X
            o=[]
            for a in range(0,len(te),100000): x=np.concatenate([d.S[te[a:a+100000]],d.U[te[a:a+100000]]],1).astype('f4'); x[:,drop]=0; xm=x.copy(); xm[:,:NS]*=-1; o.append((m.predict(x,num_threads=2)-m.predict(xm,num_threads=2))/2)
            p=p+np.concatenate(o)
        Q.append(te);TT.append(p)
    Q=np.concatenate(Q);TT=np.concatenate(TT); rep('дерева '+tag,TT,Q); np.savez('tr_'+tag.replace(' ','_').replace('/','')+'.npz',Q=Q,T=TT); return m
if __name__=='__main__':
    run('без рівнів',[]); m=run('усі рівні',list(G2)); g=m.feature_importance('gain'); g=100*g/g.sum(); print('вага',{k:round(float(g[v].sum()),1) for k,v in ix.items()},[(names[i],round(float(g[i]),2)) for i in sorted(allx,key=lambda i:-g[i])[:12]],flush=True)
