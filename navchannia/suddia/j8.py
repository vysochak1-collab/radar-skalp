from j5 import *; import n1x
M=(M1+M2)/2; X=np.nanmax(M,3); jv=jev(M,.97,E_,V_,YR_); base=dict(takeC=5.,Ux=ub(.33),Se=ai(X,.3)); REG=np.load('/home/claude/scalp/ai/rr/reg.npy')[:SH]
hh=(E_+1)//12-1; g=hh<SH; a,b=n1x.near(n1x.ALL); fa,fb=n1x.near(n1x.FOMC)
def B(news=0,deep=0.,mixed=0.,mixS=None,fomc=0):
    k=np.zeros((SH+2,2)); 
    if news: m=hh[g&(b<=news)]; k[m]=1
    if fomc: m=hh[g&(fb<=fomc)]; k[m]=1
    k[:SH][REG==4,1]=np.maximum(k[:SH][REG==4,1],deep); m=REG==2; k[:SH][m]=np.maximum(k[:SH][m],mixed); return k
if __name__=='__main__':
    rep3('база',J(jv,**base))
    for n in(3,6,12): rep3(f'без входів {n} год після новин',J(jv,blk=B(news=n),**base))
    rep3('без SHORT у глибокому ведмежому',J(jv,blk=B(deep=1.),**base)); rep3('половина SHORT у глибокому',J(jv,blk=B(deep=.5),**base))
    for m in(.5,1.): rep3(f'невизначений ринок: мінус {m:.0%} розміру',J(jv,blk=B(mixed=m),**base))
    for nm,kw in(('новини6+глибокий',dict(news=6,deep=1.)),('новини6+глибокий+невизн 50%',dict(news=6,deep=1.,mixed=.5)),('новини6+глибокий+невизн 100%',dict(news=6,deep=1.,mixed=1.))):
        rep3(nm,J(jv,blk=B(**kw),**base)); rep3(nm+' 24/7',J(jv,blk=B(**kw),by='24',**base))
    # контроль: випадкові години замість новин
    rng=np.random.default_rng(0); L=[]
    for z in range(30):
        k=B(news=6); n=np.roll(k,rng.integers(500,40000),0); E,_,_=J(jv,blk=n,**base); r=np.diff(np.log(E[::24])); L.append(r.mean()/r.std()*365**.5)
    print('контроль новин: Шарп із випадково зсунутими паузами',np.round(np.percentile(L,[5,50,95]),2))
