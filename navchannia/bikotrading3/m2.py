from m1 import *; import lightgbm as lgb,time
f['r']=np.nan; V=np.asarray(g[:,0,4,0],dtype='f8'); W2=np.asarray(g[:,4,4,0],dtype='f8')   # тейк 3R, стоп ×1 і ×2
f['r']=np.clip((V-f.cost)/f.risk,-3,8); f['r2']=np.clip((W2-f.cost)/(2*f.risk),-3,8); f['pc']=(V-f.cost)*100
FT=[c for c in f.columns if c not in('id','s','tf','coin','e','risk','mfe','mae','tm','t','yr','wk','cost','r','r2','pc')]
if __name__=='__main__':
    print('ЩО ВІДРІЗНЯЄ ПЛЮСОВІ УГОДИ: різниця середнього R між верхньою й нижньою третиною ознаки; усі стратегії разом і за родинами')
    fam={'скальп 5–15хв':f.tf<=1,'30хв–1год':(f.tf==2)|(f.tf==3),'4год':f.tf==4}
    for n,m in fam.items():
        x=f[m]; o=[]
        for c in FT:
            if c.startswith('p') and len(c)==2: continue
            v=x[c]; ok=v.notna(); y=x[ok]; 
            if ok.sum()<3000: continue
            q=y[c].rank(pct=True); hi=q>.667; lo=q<.333; a=y.yr<=2024; r=y.r2 if 0 else y.r
            d1=r[hi&a].mean()-r[lo&a].mean(); d2=r[hi&~a].mean()-r[lo&~a].mean(); s=r[hi&a].std()*np.sqrt(1/(hi&a).sum()+1/(lo&a).sum()); o.append((c,d1,d2,d1/s,r[hi&a].mean(),r[hi&~a].mean(),r[lo&a].mean(),r[lo&~a].mean()))
        o.sort(key=lambda z:-min(abs(z[1]),abs(z[2])) if z[1]*z[2]>0 else 9); print('==',n,len(x))
        for z in o[:14]: print(f'   {z[0]:28s} різниця {z[1]:+.2f}/{z[2]:+.2f} | верхня третина {z[4]:+.2f}/{z[5]:+.2f}, нижня {z[6]:+.2f}/{z[7]:+.2f}')
    X=f[FT+['s','tf']].astype('f4'); P=np.full(len(f),np.nan); z0=time.time()
    for y in range(2023,2027):
        tr=(f.yr<y).values&(f.e.values<f.e[f.yr==y].min()-4800); te=(f.yr==y).values; w=1/np.sqrt(f.groupby('id').id.transform('size').values)
        ps=0
        for sd in range(3): b=lgb.train(dict(objective='regression',learning_rate=.03,num_leaves=31,min_data_in_leaf=400,feature_fraction=.5,bagging_fraction=.5,bagging_freq=1,lambda_l2=20,verbosity=-1,num_threads=2,seed=sd),lgb.Dataset(X[tr],f.r[tr],weight=w[tr]),300); ps=ps+b.predict(X[te])
        P[te]=ps/3; print(y,round(time.time()-z0),flush=True)
    f['pred']=P; f[['id','s','tf','coin','e','r','pred']].to_parquet('pred.parquet')
    im=pd.Series(b.feature_importance('gain'),X.columns).sort_values(ascending=False); print('важливість:',', '.join(f'{k} {v/im.sum():.0%}' for k,v in im.head(14).items()))
    for n,m in {**fam,'усі':f.tf>=0}.items():
        x=f[m&f.pred.notna()]; print('==',n)
        for a,b in((0,.5),(.5,.8),(.8,.9),(.9,.95),(.95,.99),(.99,1.)):
            q=x.groupby('yr').pred.rank(pct=True); y=x[(q>a)&(q<=b)]; print(f'   прогноз {a:.0%}–{b:.0%}: n{len(y):6d}',' '.join(f'{k}: {v:+.2f}' for k,v in y.groupby('yr').r.mean().items()),f't {cl(y.r.values,y.wk.values)[1]:+.1f}, % на угоду {y.pc.mean():+.2f}')
