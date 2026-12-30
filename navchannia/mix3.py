import os,sys; exec(open('t3.py').read().split("if __name__=='__main__':")[0].replace("Fz=np.load('z_F.npy')","Fz=None"))
ks=[k for k in('A','C','A2','C2') if os.path.exists(f'ex_{k}.npz')]; E_={k:np.load(f'ex_{k}.npz') for k in ks}; Q=E_['A']['Q']; z=lambda k:n1(E_[k]['N'])+n1(E_[k]['T'])
if 'C2' in ks:
    P_={'A2':z('A2'),'C2':z('C2'),'A2+C2':z('A2')+z('C2')}
    for t,p in P_.items(): rep(t+' 20',p,Q); rep(t+' 7',p,Q,Z7)
    # угоди на годинних свічках MEXC з реальними комісіями
    from f3 import mexc; X=[mexc(c)['P'] for c in T20]; FEE=np.zeros(20); 
    for c,f in(('BTC',1),('ETH',3),('XRP',2),('ZEC',4),('TAO',2),('DOGE',1),('LINK',1),('AVAX',2),('1000PEPE',2),('ENA',2),('WLD',2)): FEE[T20.index(c)]=f
    h=d.h[Q];c=d.c[Q];s=d.s[Q]*2.; Y=np.searchsorted([YB[q] for q in range(2022,2028)],h,'right')+2021
    def sim(p,q,st,coins,H=4,base=5.,fee=1.):
        a=np.abs(p); k=np.zeros(len(a),bool)
        for y in range(2023,2027): b=(Y<y) if y>2023 else Y==2023; k|=(Y==y)&(a>=np.quantile(a[b],q))
        k=np.flatnonzero(k&np.isin(c,coins)); k=k[np.lexsort((-a[k],h[k]))]; free=0; O=[]
        for j in k:
            if h[j]<free: continue
            P=X[c[j]][h[j]:h[j]+H+1]; 
            if len(P)<H+1 or not np.isfinite(P[:,3]).all(): continue
            e=P[0,3]; sd=1 if p[j]>0 else -1; D_=st*s[j]; g=None
            for r in P[1:]:
                if sd*((r[2] if sd>0 else r[1])/e-1)*1e4<=-D_: g=min(-D_,sd*(r[0]/e-1)*1e4); break
            if g is None: g=sd*(P[-1,3]/e-1)*1e4
            O.append((g-base-2*fee*FEE[c[j]],h[j],Y[j],c[j])); free=h[j]+H
        O=np.array(O); G=O[:,0]; u,tt=cl(G,(O[:,1]//168).astype(int)); eq=np.cumsum(G); dd=(np.maximum.accumulate(eq)-eq).max(); return f"{len(G)} угод {100*(G>0).mean():.1f}% {u:+.1f}бп t{tt:+.1f} PF {G[G>0].sum()/-G[G<0].sum():.2f} {[(int((O[:,2]==y).sum()),round(float(G[O[:,2]==y].mean()),1)) for y in range(2023,2027)]} просадка {dd/100:.0f}%"
    P_['1.4']=z('A')
    for t,p in P_.items():
        for cn,co in(('20',list(range(20))),('7',Z7)):
            for q in(.8,.95,.98): print(t,cn,f'топ{100-100*q:.0f}% стоп2σ',sim(p,q,2,co),flush=True)
    p=P_['A2+C2']; print('без стопа',sim(p,.95,99,list(range(20)))); a=np.abs(p); y=d.y[Q,1]
    for lo,hi in((0,.5),(.5,.8),(.8,.95),(.95,.98),(.98,1)): k=(a>=np.quantile(a,lo))&(a<=np.quantile(a,hi)); g=np.sign(p[k])*y[k]; print(lo,hi,'поріг',round(np.quantile(a,lo),3),f'{100*(g>0).mean():.1f}% {g.mean():+.1f}',[f'{100*(g[Y[k]==q]>0).mean():.0f}%' for q in range(2023,2027)])
    # режими ринку: де ШІ сильніший
    from f4 import Day; bd=Day(X[0],0); bc=X[0][:,3]; dd=1-bc/np.fmax(bd.h365[bd.di],bc); bull=bc>=bd.m200[bd.di]; k=a>=np.quantile(a,.95); g=np.sign(p)*y
    for n,m in(('бик біля піку',bull&(dd<.1)),('бик, відкат',bull&(dd>=.1)),('невизначений',~bull&(dd<=.2)),('ведмідь',~bull&(dd>.2)&(dd<=.5)),('глибокий ведмідь',~bull&(dd>.5))): w=k&m[h]; print(n,int(w.sum()),f'{100*(g[w]>0).mean():.1f}% {g[w].mean():+.1f}' if w.sum() else '')
    hr=(h+1)%24
    for n,m in(('Азія',hr<7),('Лондон',(hr>=7)&(hr<13)),('перетин',(hr>=13)&(hr<16)),('НьюЙорк',(hr>=16)&(hr<21)),('ніч',hr>=21)): w=k&m; print(n,int(w.sum()),f'{100*(g[w]>0).mean():.1f}% {g[w].mean():+.1f}')
