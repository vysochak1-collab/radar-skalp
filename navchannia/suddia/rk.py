from j8 import *
k=B(deep=1.,mixed=1.); h0=YH[2023]; ms=pd.date_range('2023-01-01','2027-01-01',freq='MS'); mh=[int((m-pd.Timestamp('2021-01-01')).total_seconds()//3600)-h0 for m in ms]
def money(E,cash=1000.,share=.4,back=.7,peakrule=False):
    """Сейф: щомісяця 60% прибутку в сейф, раз на рік 70% сейфа назад у роботу."""
    w=cash;s=0.;pk=cash;Y={}; tot=[cash]
    for i in range(48):
        a=E[min(mh[i],len(E)-1)];b=E[min(mh[i+1],len(E)-1)]; g=w; w*=b/a; base=pk if peakrule else g; p=max(0.,w-base); t=p*(1-share); w-=t; s+=t; pk=max(pk,w)
        if ms[i+1].month==1: y=ms[i].year; Y[y]=(w+s,w,s); r=s*back; w+=r; s-=r; pk=max(pk,w)
        tot.append(w+s)
    return Y,np.array(tot)
def dd(E): return (1-E/np.maximum.accumulate(E)).max()
rows={}
for r in(.005,.01,.015,.02,.025,.03,.04,.05):
    E,Xx,T=J(jv,ra=r,rb=r/2,rc=r/2,blk=k,**base); rows[r]=E; y=[E[min(YH[z+1]-h0,len(E))-1]/E[YH[z]-h0] for z in range(2023,2027)]; d=[dd(E[YH[z]-h0:min(YH[z+1]-h0,len(E))]) for z in range(2023,2027)]; V,t=money(E); W=np.array(T); mn=[E[min(mh[i+1],len(E)-1)]/E[min(mh[i],len(E)-1)]-1 for i in range(48)]
    print(f'РИЗИК {r:.1%}: кожен рік із $1000 →',' '.join(f'{z}: ${1000*q:.0f} (просадка {b:.0%})' for z,q,b in zip(range(2023,2027),y,d)),f'| 4 роки реінвест усього ${1000*E[-1]:,.0f}, просадка {dd(E):.0%} | сейф: ${t[-1]:,.0f} (у сейфі {V[2026][2]:,.0f}) | плече макс {Xx.max():.1f}, звично {np.median(Xx):.1f} | міс. мін {min(mn):.0%} плюсових {np.mean(np.array(mn)>0):.0%}')
    p=[]; 
    for i in range(4): Vy,ty=money(E[mh[12*i]:]/E[mh[12*i]]) if 0 else (None,None)
    # кожен рік окремо: без реінвесту (прибуток щомісяця відкладаємо повністю) і за схемою 40/60
    for i in range(4):
        w=1000.;s=0.;tt=0.
        for m in range(12): q=E[min(mh[12*i+m+1],len(E)-1)]/E[min(mh[12*i+m],len(E)-1)]; tt+=1000*(q-1); g=w; w*=q; z=max(0,w-g)*.6; w-=z; s+=z
        p.append((tt,w+s))
    print('     без реінвесту на рік:',[f'{a:+.0f}' for a,_ in p],' 40/60:',[f'{b:.0f}' for _,b in p])
print('\nБУТСТРАП року з тижнів 2025–2026 (4000 спроб), і те саме, якщо перевага вдвічі менша')
rng=np.random.default_rng(1); a=YH[2025]-h0
for r,E in rows.items():
    w=np.diff(np.log(E[a::168])); 
    for nm,x in(('як на історії',w),('перевага вдвічі менша',w-w.mean()/2)):
        i=rng.integers(0,len(x)-3,(4000,13)); z=np.stack([x[i+q] for q in range(4)],2).reshape(4000,52); c=np.exp(np.cumsum(z,1)); c=np.c_[np.ones(4000),c]; D_=(1-c/np.maximum.accumulate(c,1)).max(1); print(f'{r:.1%} {nm:24s} рік: погані 10% ${1000*np.quantile(c[:,-1],.1):.0f}, середина ${1000*np.median(c[:,-1]):.0f}, хороші 10% ${1000*np.quantile(c[:,-1],.9):.0f} | просадка середина {np.median(D_):.0%}, гірші 10% {np.quantile(D_,.9):.0%} | рік у мінус {np.mean(c[:,-1]<1):.0%}')
E,Xx,T=J(jv,ra=.03,rb=.03,rc=.03,blk=k,**base); print('\nбуквально 3% на КОЖНУ угоду:',yrs((E,)),'плече',Xx.max().round(1))
for r in(.01,.02,.03):
    E,Xx,T=J(np.zeros((0,5)),ra=r,rb=r/2); print('1.9 для порівняння',r,yrs((E,)))
