"""Схема користувача: проторговка → ріст → повернення у проторговку → зняття стопів під нею → ріст → зняття стопів над вершиною → далі?"""
from o1 import *
@nb.njit(cache=True,error_model='numpy')
def scan(o,h,l,c,v,W,kw,rise,wait,back):
    """Дзеркально для SHORT через 1/ціна. Події: i входу (закриття назад над низом), стоп (мінімум зняття), H, низ, верх, тривалості."""
    n=len(c); a=np.zeros(n); a[0]=h[0]-l[0]
    for i in range(1,n): a[i]=a[i-1]+(max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))-a[i-1])/14
    out=[(0.,)*12]; out.pop(); i=W+60; 
    while i<n:
        lo=l[i-W:i].min(); hi=h[i-W:i].max(); A=a[i-1]
        if not(A>0) or (hi-lo)>kw*A or c[i]<=hi: i+=1; continue
        # вихід угору: чекаємо ріст щонайменше rise×висоти, далі повернення й зняття низу
        H=h[i]; j=i; ip=i; ok=False; swept=-1; slo=1e300; end=min(i+wait,n)
        while j<end:
            if h[j]>H and swept<0: H=h[j]; ip=j
            if swept<0 and l[j]<lo:
                if H<hi+rise*(hi-lo): break
                swept=j; slo=l[j]
            if swept>=0:
                slo=min(slo,l[j])
                if c[j]>lo: ok=True; break
                if j-swept>back or c[j]<lo-1.5*A: break
            j+=1
        if ok: out.append((float(j),slo,H,lo,hi,A,float(ip-i),float(j-ip),float(j-swept),v[swept:j+1].max()/(v[i-W:i].mean()+1e-300),(H-hi)/(hi-lo),float(i))); i=j+1
        else: i+=max(1,W//6)
    return out
@nb.njit(cache=True)
def race(O,Hh,L,C,e,sd,st,tg,hold):
    p=C[e]; n=len(C); 
    for j in range(e+1,min(e+hold,n)):
        lo=L[j] if sd>0 else Hh[j]; hi=Hh[j] if sd>0 else L[j]
        if sd*(lo-st)<=0: return -1.,j,sd*((st if sd*(O[j]-st)>0 else O[j])/p-1)
        if sd*(hi-tg)>=0: return 1.,j,sd*(max(tg,O[j]) if sd>0 else min(tg,O[j]))*1./p-sd
    j=min(e+hold,n)-1; return 0.,j,sd*(C[j]/p-1)
if __name__=='__main__':
    al=[]
    for ci,k in enumerate(T20):
        X,a0=load(k); o5,h5,l5,c5=X[:,:4].T
        for tf,q in((1,3),(3,12),(4,48)):
            s,(o,h,l,c,v,d,oi)=agg(X,a0,q); 
            for W in(12,24,48):
                for sd in(1,-1):
                    Z=(o,h,l,c) if sd>0 else(1/o,1/l,1/h,1/c)
                    for e in scan(*Z,v,W,{12:3.6,24:5.,48:7.}[W],1.,W*8,6):
                        i=int(e[0]); e5=s+(i+1)*q-1; slo,H,lo,hi=(x if sd>0 else 1/x for x in e[1:5]); p=c5[e5]; st=slo*(1-sd*.001); ds=sd*(p-st)/p; dt=sd*(H-p)/p
                        if ds<=.001 or dt<=.003 or e5+q*200>=N5: continue
                        r,j,x=race(o5,h5,l5,c5,e5,sd,st,H,q*300); f1=[]
                        # друга фаза: взяли H — що далі за такий самий час
                        if r>0: T_=min(j+max(q*12,(j-e5)),N5-1); up=sd*(c5[T_]/H-1); mx=(h5[j:T_+1].max()/H-1) if sd>0 else -(l5[j:T_+1].min()/H-1); mn=(l5[j:T_+1].min()/H-1) if sd>0 else -(h5[j:T_+1].max()/H-1); f1=[up,mx,mn]
                        else: f1=[np.nan]*3
                        x3=race(o5,h5,l5,c5,e5,sd,st,p*(1+sd*3*ds),q*300)[2]; x5=race(o5,h5,l5,c5,e5,sd,st,p*(1+sd*5*ds),q*300)[2]
                        al.append((ci,tf,W,sd,e5,ds,dt,r,(j-e5)/12,x,x3,x5,*f1,*e[6:11],e[5]*(1 if sd>0 else 1)/ (c[i] if sd>0 else 1/c[i])))
    z=pd.DataFrame(al,columns='c tf W sd e ds dt r hrs x x3 x5 up mx mn tr tb sw vol rise atr'.split()); z.to_parquet('z.parquet')
    from st6 import cl,fee
    z['yr']=pd.to_datetime(T0+(z.e+1)*300000,unit='ms').dt.year; z['wk']=(z.e//2016).astype(int); z['cost']=5e-4+2*fee[z.c]
    print('подій',len(z)); TN={1:'15хв',3:'1год',4:'4год'}
    def rep(n,g):
        if len(g)<40: return
        p0=(g.ds/(g.ds+g.dt)); w=(g.r>0).astype(float); R=((g.x-g.cost)/g.ds).values; R3=((g.x3-g.cost)/g.ds).values; R5=((g.x5-g.cost)/g.ds).values; u,t=cl((w-p0).values,g.wk.values); a=g.yr<=2024; b=cl(np.clip(R,-3,30),g.wk.values)
        print(f'{n:34s} n{len(g):6d} зняли верх {w.mean():.0%}, випадково було б {p0.mean():.0%} (t{t:+.1f}) | ціль-вершина {R[a].mean():+.2f}/{R[~a].mean():+.2f}R t{b[1]:+.1f} | 3R {R3[a].mean():+.2f}/{R3[~a].mean():+.2f} 5R {R5[a].mean():+.2f}/{R5[~a].mean():+.2f} | час {g.hrs[g.r>0].median():.0f} год',flush=True)
    for tf in(1,3,4):
        rep(f'{TN[tf]} усі',z[z.tf==tf])
        for sd in(1,-1): rep(f'{TN[tf]} {"LONG" if sd>0 else "SHORT"}',z[(z.tf==tf)&(z.sd==sd)])
        for W in(12,24,48): rep(f'{TN[tf]} проторговка {W} свічок',z[(z.tf==tf)&(z.W==W)])
        rep(f'{TN[tf]} обсяг на знятті ×3+',z[(z.tf==tf)&(z.vol>3)]); rep(f'{TN[tf]} швидке повернення (1 свічка)',z[(z.tf==tf)&(z.sw==0)]); rep(f'{TN[tf]} ріст ≥3 висоти',z[(z.tf==tf)&(z.rise>=3)])
        g=z[(z.tf==tf)&(z.r>0)]; print(f'   після зняття вершини: далі вгору {(g.up>0).mean():.0%}, середнє {g.up.mean()*100:+.2f}% (t{cl(g.up.values,g.wk.values)[1]:+.1f}); найдалі вперед {g.mx.median()*100:.1f}%, назад {g.mn.median()*100:.1f}%')
