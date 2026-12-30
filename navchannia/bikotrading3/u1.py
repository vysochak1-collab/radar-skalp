"""Супровід угод «як у Юрія» на відібраних суддею й на всіх сигналах."""
from pf import *
import numba as nb
x=load_pred()
@nb.njit(cache=True)
def man(o,h,l,c,v,dl,E,SD,RK,HD,mode,COST):
    n=len(E); out=np.full(n,np.nan); N=len(c)
    for q in range(n):
        e=E[q]; sd=SD[q]; p=c[e]; R=RK[q]; cs=COST[q]; hold=min(HD[q],N-1-e); st=p*(1-sd*R); pos=1.; pnl=-cs; mx=0.; ad=0; tries=0; avg=p; T=3.
        # обсяг-орієнтир: середній за 288
        sv=0.
        for j in range(max(0,e-288),e): sv+=v[j]
        sv/=288.; j=e+1; end=e+hold; done=False; p1=False;p2=False
        while j<=end:
            lo=l[j] if sd>0 else h[j]; hi=h[j] if sd>0 else l[j]
            if sd*(lo-st)<=0:
                f=st if sd*(o[j]-st)>0 else o[j]; pnl+=pos*sd*(f/p-1); pos=0.
                if mode==5 and tries<1 and mx<3:   # перезахід: протягом 12 свічок закриття знову за входом
                    k=j; ok=False
                    while k<min(j+12,end):
                        if sd*(c[k]-p)>0: ok=True;break
                        k+=1
                    if ok:
                        tries+=1; pnl-=cs; # новий вхід за ціною c[k], той самий стоп-розмір
                        f0=c[k]; pos=1.; pnl-=sd*(f0/p-1)*1.; st=f0*(1-sd*R); mx=0.; j=k+1; continue
                break
            m=sd*(hi/p-1)/R; 
            if m>mx: mx=m
            if mode in(0,1,2,5) and m>=3 and mode!=1 and mode!=2: pnl+=pos*3*R; pos=0.; break
            if mode==1:  # частинами: 1/3 на 1R (далі БЗ), решта 5R
                if not p1 and m>=1: pnl+=1/3*R; pos-=1/3; p1=True; st=p
                if m>=5: pnl+=pos*5*R; pos=0.; break
            if mode==2:  # 35% на 5R, половина решти на 7R, далі трейлінг 3R, без БЗ
                if not p1 and m>=5: pnl+=.35*5*R; pos-=.35; p1=True
                if not p2 and m>=7: pnl+=.325*7*R; pos-=.325; p2=True
                if p1: s2=p*(1+sd*(mx-3)*R); st=max(st,s2) if sd>0 else min(st,s2)
            if mode==3 or mode==6: # докупка по 1/2 на +1R і +2R, стоп до середньої; тейк 4R
                if ad==0 and m>=1: pnl-=.5*cs+0*.5; pos+=.5; pnl-=.5*1*R; ad=1; 
                elif ad==1 and m>=2: pos+=.5; pnl-=.5*cs+.5*2*R; ad=2
                if mode==3 and ad>0: s2=p*(1+sd*(ad-1)*R*.75+0); st=max(st,s2) if sd>0 else min(st,s2)
                if m>=4: pnl+=pos*4*R; pos=0.; break
            if mode==4:  # закрити все на першому великому зустрічному обсязі, якщо вже в плюсі ≥1R; тейк 8R
                if m>=8: pnl+=pos*8*R; pos=0.; break
                if sd*(c[j]/p-1)/R>=1 and v[j]>=3*sv and sd*dl[j]<-.1*v[j]: pnl+=pos*sd*(c[j]/p-1); pos=0.; break
            if mode==7:  # трейлінг 2R від максимуму після +2R, без тейку
                if mx>=2: s2=p*(1+sd*(mx-2)*R); st=max(st,s2) if sd>0 else min(st,s2)
            if mode==8 and m>=5: pnl+=pos*5*R; pos=0.; break
            if mode==9 and m>=1: # ранній беззбиток на +1R, тейк 5R
                st=p
                if m>=5: pnl+=pos*5*R; pos=0.; break
            j+=1
        if pos>0: pnl+=pos*sd*(c[min(end,N-1)]/p-1)
        out[q]=pnl/R
    return out
import sys; sys.path[:0]=['/home/claude/scalp/ai/v6','/home/claude/scalp/ai/rr']
from n1 import load,T20
NM={0:'база: стоп + 3R',8:'стоп + 5R',9:'5R, стоп у беззбиток на +1R',1:'1/3 на 1R + беззбиток, решта 5R',2:'35% на 5R, половина на 7R, далі трейлінг',7:'трейлінг 2R від максимуму',3:'докупка на +1R і +2R, стоп підтягую, 4R',6:'докупка, стоп на місці, 4R',4:'вихід на великому зустрічному обсязі',5:'3R + перезахід після стопу'}
HO={0:288,1:576,2:600,3:1200,4:4800}; 
R={m:np.full(len(x),np.nan) for m in NM}
pos=np.arange(len(x)); 
for ci,kk in enumerate(T20):
    s=np.where(x.coin.values==ci)[0]; 
    if not len(s): continue
    g=x.iloc[s]; X,_=load(kk); o,h,l,c,v,dl,oi=X.T
    for m in NM: R[m][s]=man(o.copy(),h.copy(),l.copy(),c.copy(),np.nan_to_num(v),np.nan_to_num(dl),g.e.values.astype(np.int64),np.where(g['бік'].values>0,1.,-1.),g.risk.values.astype(float),np.array([HO[t] for t in g.tf.values],np.int64),m,g.cost.values.astype(float))
y=x.yr.values; f=(x.pred>=x.th).values; wk=x.wk.values
for nm,s in(('ВІДІБРАНІ СУДДЕЮ',f),('УСІ СИГНАЛИ',np.ones(len(x),bool))):
    print(nm,s.sum())
    for m in NM:
        v=R[m]; r=[np.nanmean(v[s&(y==q)]) for q in range(2023,2027)]; print(f'  {NM[m]:44s}',' '.join(f'{q:+.2f}' for q in r),f'| середнє {np.nanmean(v[s]):+.3f} розкид {np.nanstd(v[s]):.2f} відношення {np.nanmean(v[s])/np.nanstd(v[s]):+.3f} t{cl(v[s],wk[s])[1]:+.1f} плюсових {(v[s]>0).mean():.0%}')
