from stat5 import *
old=d.yr<2025; d['w']=d.wk.astype(int)
def line(tag,m,x='r3',mn=60):
    o=[]
    for nm,q in(('21–24',old),('25–26',~old)):
        g=d[m&q]
        if len(g)<mn: o.append(f'{nm}: {len(g)}'); continue
        net=(g[x]-g.cost).values.astype('f8'); R=net/g.risk.values; u,t=cl(R,g.w.values); o.append(f"{nm}: n{len(g)} пл {100*(net>0).mean():.0f}% {R.mean():+.3f}R t{t:+.1f} {1e4*net.mean():+.0f}бп")
    print(f'{tag:58s}',' | '.join(o),flush=True)
B=d.star+d.engulf>0; V=d.volr>=2
for tn in range(5):
    f=d.tf==tn; print('=====',TN[tn])
    for x in('r2','r3','rt') if tn in(2,3) else ('r3',): 
        line('хибний пробій, усі, тейк '+x,f&(d.type==0),x)
    a=f&(d.type==0); line('  + рівень 2+ дотики',a&(d.touch>=2)); line('  + рівень 3+ дотики',a&(d.touch>=3)); line('  1 бар',a&(d.nb==0)); line('  2 бари',a&(d.nb==1)); line('  складний',a&(d.nb>=2))
    line('  + великий обсяг x2',a&V); line('  + зірка/поглинання',a&B); line('  + обсяг + свічка',a&V&B); line('  + обсяг + свічка + 2 дотики',a&V&B&(d.touch>=2)); line('  + обсяг x3 + обидві свічки',a&(d.volr>=3)&(d.star>0)&(d.engulf>0))
    b=f&(d.type==1); line('пробій, усі',b); line('  + 2+ дотики',b&(d.touch>=2)); line('  + обсяг x2 на пробої',b&V); line('  + 2+ дотики, без обсягу на дотиках, дрібні свічки, обсяг x2',b&(d.touch>=2)&(d.tvol<1.5)&(d.trend<1)&(d.approach<.9)&V)
    line('ретест рівня',f&(d.type==3)); line('  + обсяг x1.5, 2+ дотики',f&(d.type==3)&(d.volr>=1.5)&(d.touch>=2))
    e=f&(d.type==2)
    for n_,k in(('зірка / перевернутий молот… (тінь)','star'),('поглинання','engulf'),('повішений / молот','hang'),('доджі','doji')): line('свічка: '+n_,e&(d[k]>0)); line('   + великий обсяг x3 (за 8 свічок)',e&(d[k]>0)&(d.volr>=3))
    line('свічка: зірка І поглинання + обсяг x3',e&(d.star>0)&(d.engulf>0)&(d.volr>=3)); line('свічка + дивергенція обсягу',e&B&(d['div']<.7))
