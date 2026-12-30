from pb import *
import pb
h0=YH[2023]; E1,X1,T1,_=sim(**C1()); r1=np.diff(E1)/E1[:-1]; z=d.z.values; m=FL['обсяг x2 і 2+ дотики'](d)&~(z<-4)
Y3=[('21–22',2021,2023),('23–24',2023,2025),('25–26',2025,2027)]
def run(q,ex='тейк 5R',slip=None,P_=None,CL_=None,**k):
    ev=np.c_[q.h,q.coin,q.sd,q.stop,q.tf-3].astype('f8'); a=EXI[ex]; return bb(P,W,CL if CL_ is None else CL_,FEE,SLIP if slip is None else slip,ev,0,HH-2,.01,a['take'],a['donm'],DON[4,20][0],DON[4,20][1],DON[24,20][0],DON[24,20][1],a['hold4'],a['hold1'],8,6,4.,1.)
def rp(t,R): E,X,T=R; r=np.diff(E[h0:])/E[h0:-1]; n=min(len(r),len(r1)); M=np.r_[1,np.cumprod(1+r1[:n]+.5*r[:n])]; print(f'{t:34s}',' '.join(f'{100*x[1]:+.0f}%/п{100*x[2]:.0f}' for x in st2(E,0,Y3)),'| з ШІ',' '.join(f'{100*x[1]:+.0f}%/п{100*x[2]:.0f} Ш{x[3]:.1f}' for x in st2(M,h0,Y3[1:])),flush=True)
q=d[m]; B=run(q); rp('основа',B)
for s in(10,20,40): rp(f'витрати {s} бп за коло',run(q,slip=s/1e4))
for dl in(1,2,4):    # вхід із затримкою у годинах за гіршою/поточною ціною
    q2=q.copy(); q2['h']=q2.h+dl; rp(f'вхід на {dl} год пізніше',run(q2.sort_values(['h','volr'],ascending=[True,False])))
KH=(q.h+1+2)%24; rp('без входів уночі (Київ 1–9)',run(q[~((KH>=1)&(KH<9))])); 
q2=q.copy(); kh=(q2.h+1+2)%24; q2['h']=np.where((kh>=1)&(kh<9),q2.h+(9-kh),q2.h); rp('нічні сигнали беремо о 9 ранку',run(q2.sort_values(['h','volr'],ascending=[True,False])))
T=np.array(B[2]); t=pd.DataFrame(T,columns='h c s pn dur tf ref'.split()); t['r']=t.pn/t.ref; print('угод',len(t),'плюс',round((t.r>0).mean(),2),'сер. год',t.dur.mean().round(0),'| внесок монет %:',{T20[int(c)]:round(100*v) for c,v in t.groupby('c').r.sum().sort_values().items()})
for x in t.groupby('c').r.sum().sort_values(ascending=False).index[:1]: rp('без '+T20[int(x)],run(q[q.coin!=x]))
rp('без ZEC TAO WLD ENA',run(q[~q.coin.isin([T20.index(k) for k in('ZEC','TAO','WLD','ENA')])])); rp('без 3 найкращих монет',run(q[~q.coin.isin(t.groupby('c').r.sum().nlargest(3).index)])); rp('лише BTC ETH SOL BNB XRP',run(q[q.coin<5]))
rp('лише LONG',run(q[q.sd>0])); rp('лише SHORT',run(q[q.sd<0])); rp('навпаки (проти пробою)',run(q.assign(sd=-q.sd,stop=2*CL[q.coin.astype(int),q.h]-q.stop)))
s=t.r.sort_values(); print('сума R%: усі',round(100*s.sum()),'без 10 найкращих угод',round(100*s[:-10].sum()),'без 30',round(100*s[:-30].sum()))
rng=np.random.default_rng(0); o=[]
for _ in range(40):  # контроль: ті самі сигнали, зсунуті на випадковий час, стоп на тій самій відстані
    sh_=int(rng.integers(500,8000)); k=q.copy(); ds=np.abs(CL[k.coin.astype(int),k.h]-k.stop)/CL[k.coin.astype(int),k.h]; k['h']=(k.h+sh_)%(HH-10); c_=CL[k.coin.astype(int),k.h]; k['stop']=c_*(1-k.sd*ds); k=k[np.isfinite(k.stop)].sort_values(['h','volr'],ascending=[True,False]); E,_,_=run(k); o.append([x[3] for x in st2(E,0,[('a',2021,2027)])][0])
print('Шарп справжній',round(st2(B[0],0,[('a',2021,2027)])[0][3],2),'| випадковий час: середній',np.nanmean(o).round(2),'найкращий із 40',np.nanmax(o).round(2))
