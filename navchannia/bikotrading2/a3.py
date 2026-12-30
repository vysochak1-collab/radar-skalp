import st6; from st6 import *
import pandas as pd
d=pd.read_parquet('evk.parquet').reset_index(drop=True); d['t']=pd.to_datetime(T0+(d.e.values+1)*300000,unit='ms'); d['yr']=d.t.dt.year; d['wk']=(d.e//2016).astype(int); d['coin']=d.coin.astype(int); d['cost']=5e-4+2*fee[d.coin]; d=d[(d.risk>.0005)&(d.risk<.5)]
def show(n,x,cs=('r1','r3','rt','m3','mt','md')):
    z=[]
    for c in cs:
        r=row(x,c); z.append('     —     ' if r is None else f'{r[2]:+.2f}/{r[4]:+.2f}({r[6]:+.1f})')
    print(f'   {n:46s} n{len(x):6d}',' '.join(f'{c} {q}' for c,q in zip(cs,z)))
if __name__=='__main__':
    for tf in(3,4):
        for vn,vf in(('будь-який об\'єм',0),('об\'єм ≥2×',2.)):
            x=d[(d.s==3)&(d.tf==tf)&(d.p2>=vf)]; print('ВИХІД ІЗ БАЗИ',TN[tf],vn)
            for a,b in((-9,-.05),(-.05,0),(0,.05),(.05,.1),(.1,.2),(.2,9)): show(f'зміна OI {a:+.0%}…{b:+.0%}',x[(x.p1>=a)&(x.p1<b)])
            show('усі разом',x); show('OI ≥+3%',x[x.p1>=.03]); show('OI ≥+5%',x[x.p1>=.05]); show('OI <+5%',x[x.p1<.05])
    for tf in(2,3,4):
        x=d[(d.s==1.5)&(d.tf==tf)&(d.tr>0)]; print('ЗАСАДЖЕНІ НА ЗЛАМІ за трендом',TN[tf])
        show('усі виходи з боковика',x); show('OI ≥3%, унизу ≥60%',x[(x.p1>=.03)&(x.p2>=.6)]); show('OI ≥3%, угорі',x[(x.p1>=.03)&(x.p2<.4)]); show('OI ≤0',x[x.p1<=0]); show('OI ≥0, унизу ≥60%',x[(x.p1>=0)&(x.p2>=.6)])
        y=d[(d.s==1)&(d.tf==tf)&(d.tr>0)]; print(' від межі за трендом'); show('усі',y); show('OI ≥3%, унизу ≥60%',y[(y.p1>=.03)&(y.p2>=.6)]); show('OI ≤0',y[y.p1<=0])
    x=d[(d.s==3)&(d.tf==4)&(d.p2>=2)&(d.p1>=.05)]; print('проштовхування 4год об≥2 OI≥5 за роками'); 
    for c in('r3','rt','m3'): print(c,{y:(round(np.nanmean(net(g,c)),2),len(g)) for y,g in x.groupby('yr')},'LONG',round(np.nanmean(net(x[x.sd>0],c)),2),'SHORT',round(np.nanmean(net(x[x.sd<0],c)),2),'монет у плюсі',sum(np.nanmean(net(g,c))>0 for _,g in x.groupby('coin')),'з',x.coin.nunique())
