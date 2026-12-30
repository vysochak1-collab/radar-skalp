from stat5 import *
D=np.load('/home/claude/scalp/ai/rr/d.npz'); S=D['S']; F=np.nan_to_num(D['F']).astype('f8'); CF=np.concatenate([np.zeros((20,1)),np.cumsum(F,1)],1)
b=d[(d.type==1)&(d.tf>=2)].copy(); PX={k:load(k)[0] for k in T20}
@nb.njit(cache=True)
def tr(O,H,L,C,e,sd,st,take,hold,q,don,A,atrk):
    """стоп, тейк (у R), ковзний стоп: мінімум останніх don свічок ТФ (don>0) або atrk·ATR від найкращого закриття."""
    p=C[e]; R=sd*(p-st); n=len(C); best=p
    for j in range(e+1,min(e+hold*q+1,n)):
        lo=L[j] if sd>0 else H[j]; hi=H[j] if sd>0 else L[j]
        if sd*(lo-st)<=0: x=st if sd*(O[j]-st)>0 else O[j]; return sd*(x/p-1),j
        if take>0 and sd*(hi-p)>=take*R: return max(take*R/p,sd*(O[j]/p-1)),j
        if (j-e)%q==0:
            if don>0 and j-don*q>=0:
                z=L[j-don*q+1:j+1].min() if sd>0 else H[j-don*q+1:j+1].max()
                if sd*(z-st)>0: st=z
            if atrk>0:
                if sd*(C[j]-best)>0: best=C[j]
                z=best-sd*atrk*A
                if sd*(z-st)>0: st=z
    j=min(e+hold*q,n-1); return sd*(C[j]/p-1),j
QQ=list(TF.values())
def go(b,take=3.,hold=100,don=0,atrk=0.,stopk=0.):
    r=np.empty(len(b)); x=np.empty(len(b),int); rk=np.empty(len(b))
    for i,(ci,t,e,sd,st,A) in enumerate(zip(b.coin.astype(int),b.tf.astype(int),b.e,b.sd,b.stop,b.atr)):
        X=PX[T20[ci]]; 
        if stopk>0: st=X[e,3]-sd*stopk*A
        r[i],x[i]=tr(X[:,0],X[:,1],X[:,2],X[:,3],e,sd,st,take,hold if t<4 else 30,QQ[t],don,A,atrk); r[i]-=sd*(CF[ci,min((x[i]+1)//12,CF.shape[1]-1)]-CF[ci,(e+1)//12]); rk[i]=abs(st/X[e,3]-1)
    return r-b.cost.values,rk,x
def sh(tag,b,r,rk,per=None):
    o=[]; y=b.yr.values
    for nm,q in (('21–24',y<2025),('25–26',y>=2025)):
        if q.sum()<30: o.append(f'{nm}: {q.sum()}'); continue
        R=(r/rk)[q]; u,t=cl(R,b.wk.values[q].astype(int)); o.append(f'{nm}: n{q.sum()} {100*(r[q]>0).mean():.0f}% {u:+.3f}R t{t:+.1f} {1e4*r[q].mean():+.0f}бп PF {R[R>0].sum()/-R[R<0].sum():.2f}')
    o.append('роки '+' '.join(f'{(r/rk)[y==Y].mean():+.2f}' for Y in range(2021,2027))); print(f'{tag:44s}',' | '.join(o),flush=True)
if __name__=='__main__':
    for t in(2,3,4):
        k=b[b.tf==t]; print('=====',TN[t],'з фандингом')
        for nm,a in(('тейк 3R',dict()),('тейк 5R',dict(take=5.)),('без тейка',dict(take=0.)),('ковзний: мінімум 10 свічок',dict(take=0.,don=10,hold=300)),('ковзний: мінімум 20 свічок',dict(take=0.,don=20,hold=300)),('ковзний 3 ATR',dict(take=0.,atrk=3.,hold=300)),('стоп 2 ATR, ковзний 3 ATR',dict(take=0.,atrk=3.,hold=300,stopk=2.)),('стоп 3 ATR, ковзний 4 ATR',dict(take=0.,atrk=4.,hold=300,stopk=3.))): r,rk,x=go(k,**a); sh(nm,k,r,rk)
        r,rk,x=go(k,take=0.,don=20,hold=300)
        for nm,m in(('LONG',k.sd>0),('SHORT',k.sd<0),('2+ дотики',k.touch>=2),('3+ дотики',k.touch>=3),('обсяг x2',k.volr>=2),('обсяг x3',k.volr>=3),('обсяг <1.5',k.volr<1.5),('дрібні свічки до пробою',k.approach<.8),('великі свічки до пробою',k.approach>1.1),('обсяг на дотиках >3',k.tvol>3),('обсяг на дотиках <1.5',k.tvol<1.5),('рівень старий >100',k.age>100),('рівень свіжий <40',k.age<40),('ціна була впритул',k.trend<.5)): m=m.values; sh('  '+nm,k[m],r[m],rk[m])
        z=np.array([S[(e+1)//12-1,c] if (e+1)//12-1<len(S) else np.nan for e,c in zip(k.e,k.coin.astype(int))])*k.sd.values
        for nm,m in(('ШІ за пробій (z>1)',z>1),('ШІ майже нейтральний',np.abs(z)<=1),('ШІ проти (z<−1)',z<-1),('ШІ сильно за (z>4)',z>4),('ШІ сильно проти (z<−4)',z<-4)): sh('  '+nm,k[m],r[m],rk[m])
