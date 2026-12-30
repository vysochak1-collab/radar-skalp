from j5 import *; import n1x
M=(M1+M2)/2; X=np.nanmax(M,3); jv=jev(M,.97,E_,V_,YR_); R=J(jv,takeC=5.,Ux=ub(.33),Se=ai(X,.3)); T=pd.DataFrame(np.array(R[2]),columns='h c sd pnl hrs why ref src stop ent ix'.split()); T['r']=T.pnl/T.ref/T.src.map({0:.01,1:.005,2:.005}); T['m']=T.pnl/T.ref*100; T['h0']=(T.h-T.hrs).astype(int); d=pd.to_datetime('2021-01-01')+pd.to_timedelta(T.h0+1,unit='h'); T['t']=d; T['yr']=d.dt.year; T.to_parquet('T2.parquet'); SN={0:'прогноз ШІ',1:'пробої',2:'суддя'}
i=T.h0.values-H0; REG=np.load('/home/claude/scalp/ai/rr/reg.npy'); RN=['бик біля піка','бик, відкат','невизначений','ведмідь','глибокий ведмідь']
u=d.dt.hour.values; ny=t_=pd.DatetimeIndex(d).tz_localize('UTC').tz_convert('America/New_York').hour.values; ld=pd.DatetimeIndex(d).tz_localize('UTC').tz_convert('Europe/London').hour.values
ses=np.where((ny>=9)&(ld<16),'Лондон+НЙ',np.where((ld>=8)&(ld<16),'Лондон',np.where((ny>=9)&(ny<16),'Нью-Йорк',np.where(u<8,'Азія','пізній вечір'))))
a,b=n1x.near(n1x.ALL); nw=np.where(a[i]<=6,'за ≤6 год до новин',np.where(b[i]<=6,'≤6 год після новин',np.where(a[i]<=24,'за 6–24 год до','інше')))
dv=np.load('/home/claude/scalp/ai/d/dvol_BTC.npy') if os.path.exists('/home/claude/scalp/ai/d/dvol_BTC.npy') else None
bv=XF[0,:,NM.index('n vol')]; bv5=pd.Series(bv).rolling(24*90,min_periods=500).rank(pct=True).values[i]; vol=np.where(bv5<.33,'BTC спокійний',np.where(bv5<.67,'BTC звичайний','BTC бурхливий'))
r1=np.abs(XF[0,:,NM.index('s BTC 1г')]); sh=pd.Series(r1).rolling(12).max().values[i]; shock=np.where(sh>4,'був ривок BTC за 12 год','без ривка')
def tab(n,k,order=None):
    print(f'\n{n}'); 
    for s in (2,1,0,None):
        m=np.ones(len(T),bool) if s is None else (T.src==s).values; o=[]
        for v in(order or sorted(set(k))):
            g=T[m&(k==v)]; 
            if len(g)>=15: w=(g.h0//168).values; y=(g.m if s is None else g.r); _,t=cl(y.values,w); e=y[g.yr<=2024].mean(); f=y[g.yr>=2025].mean(); o.append(f'{v}: {len(g)}, +{(g.r>0).mean():.0%}, {y.mean():+.3f} ({e:+.2f}/{f:+.2f}) t{t:+.1f}')
        print(' ',SN.get(s,'РАЗОМ, % рахунку'),'|',' | '.join(o))
from st6 import cl
tab('СТАН РИНКУ',np.array(RN)[REG[T.h0.values]],RN); tab('СЕСІЯ',ses,['Азія','Лондон','Лондон+НЙ','Нью-Йорк','пізній вечір']); tab('НОВИНИ (ФРС, інфляція, зайнятість)',nw,['за ≤6 год до новин','≤6 год після новин','за 6–24 год до','інше']); tab('ВОЛАТИЛЬНІСТЬ',vol,['BTC спокійний','BTC звичайний','BTC бурхливий']); tab('РИВОК',shock); tab('ДЕНЬ',np.array(['пн','вт','ср','чт','пт','сб','нд'])[d.dt.dayofweek.values],['пн','вт','ср','чт','пт','сб','нд']); tab('БІК',np.where(T.sd>0,'LONG','SHORT')); tab('БІК×РЕЖИМ',np.char.add(np.where(T.sd>0,'L ','S '),np.array(RN)[REG[T.h0.values]].astype(str)))
fg=np.load('/home/claude/scalp/ai/v3/fng16.npy') if os.path.exists('/home/claude/scalp/ai/v3/fng16.npy') else None; print(None if fg is None else (fg.shape,fg[-5:]))
