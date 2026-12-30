from j8t import *
k=B(deep=1.,mixed=1.); b0=dict(blk=k,**base); h0=YH[2023]; ms=pd.date_range('2023-01-01','2027-01-01',freq='MS'); mh=[int((m-pd.Timestamp('2021-01-01')).total_seconds()//3600)-h0 for m in ms]; dd=lambda E:(1-E/np.maximum.accumulate(E)).max(); rng=np.random.default_rng(1)
rep3('без межі, старий порядок 1%',J(jv,**b0)); rep3('без межі, суддя перед пробоями 1%',J(jv,order=(0,2,1),**b0))
for t in(2,99):
    for r in(.015,.02,.03,.04,.05):
        if t==99 and r>.03: continue
        E,Xx,T=J(jv,ra=r,rb=r/2,rc=r/2,tot=t,order=(0,2,1),**b0); T=np.array(T); y=[E[min(mh[12*i+12],len(E)-1)]/E[mh[12*i]] for i in range(4)]; d=[dd(E[mh[12*i]:min(mh[12*i+12],len(E))]) for i in range(4)]; p=[]
        for i in range(4):
            w=1000.;s=0.;a=0.
            for m in range(12): q=E[min(mh[12*i+m+1],len(E)-1)]/E[min(mh[12*i+m],len(E)-1)]; a+=1000*(q-1); g=w; w*=q; z=max(0,w-g)*.6; w-=z; s+=z
            p.append((a+1000,w+s))
        x=np.diff(np.log(E[mh[24]::168])); L=[]
        for sh in(0,.5): i=rng.integers(0,len(x)-3,(4000,13)); u=np.stack([(x-x.mean()*sh)[i+q] for q in range(4)],2).reshape(4000,52); c=np.c_[np.ones(4000),np.exp(np.cumsum(u,1))]; D_=(1-c/np.maximum.accumulate(c,1)).max(1); L.append((1000*np.median(c[:,-1]),np.median(D_),np.quantile(D_,.9),np.mean(c[:,-1]<1)))
        mo=[E[min(mh[i+1],len(E)-1)]/E[min(mh[i],len(E)-1)]-1 for i in range(48)]
        print(f'межа {t} ризик {r:.1%}: ',[f'${1000*q:.0f}/{b:.0%}' for q,b in zip(y,d)],f'найгірша {dd(E):.0%} | сейф',[f'${b:.0f}' for _,b in p],'без реінв',[f'${a:.0f}' for a,_ in p],f'| половина переваги ${L[1][0]:.0f} DD {L[1][1]:.0%}/{L[1][2]:.0%} мінус {L[1][3]:.0%} | угод {len(T)/48:.0f}/міс',[int((T[:,7]==s).sum()) for s in range(3)],f'плюс {(T[:,3]>0).mean():.0%} міс+ {np.mean(np.array(mo)>0):.0%} гірший {min(mo):.0%} плече {Xx.max():.1f}',flush=True)
