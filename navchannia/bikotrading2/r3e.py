from r3c import *
S6=mk(P2,'six'); rng=np.random.default_rng(1); b=dict(slB=4,same=3,against=99.)
def sh(E): e=E[::24]; r=np.diff(np.log(e)); return r.mean()/r.std()*365**.5
print('Шарп справжній: проштовх.',round(sh(go(S6,A=False,**b)[0]),2))
for nm,lo,hi in(('будь-який день історії',-SH,SH),('на 10–120 днів пізніше',10*24,120*24)):
    z=[]
    for i in range(40):
        x=S6.copy(); s=rng.integers(lo//24,hi//24,len(x))*24; n=(x.h+s)%(SH-3) if lo<0 else x.h+s; ok=(n>0)&(n<SH-2)&np.isfinite(CL[x.c.values,np.clip(n,0,SH-3)]); x=x[ok]; n=n[ok]; q=CL[x.c.values,n.values]/x.close; x['stop']=x.stop*q; x['level']=x.level*q; x['close']=x.close*q; x['h']=n; x=x[np.isfinite(x.stop)].sort_values('h'); z.append(sh(go(x,A=False,**b)[0]))
    print(nm,'середній',np.mean(z).round(2),'найкращий',np.max(z).round(2),'кращих за справжній',(np.array(z)>=sh(go(S6,A=False,**b)[0])).sum())
