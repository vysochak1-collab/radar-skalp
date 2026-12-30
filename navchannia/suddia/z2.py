from j5 import *; from st6 import cl,fee
z=pd.read_parquet('z.parquet'); z['yr']=pd.to_datetime(1609459200000+(z.e+1)*300000,unit='ms').dt.year; z['wk']=(z.e//2016).astype(int); z['cost']=5e-4+2*fee[z.c]; z['R']=np.clip((z.x-z.cost)/z.ds,-3,30); z['R3']=np.clip((z.x3-z.cost)/z.ds,-3,4);z['R5']=np.clip((z.x5-z.cost)/z.ds,-3,6)
z=z.sort_values(['c','tf','sd','e','W']).drop_duplicates(['c','tf','sd','e']); print('різних подій',len(z))
X=np.nanmax((M1+M2)/2,3); i=((z.e+1)//12-1-H0).astype(int); k=(i>=0)&(i<X.shape[1]); z=z[k]; i=i[k]; s=(z.sd<0).astype(int); z['j']=X[z.c,i,s]; z['jo']=X[z.c,i,1-s]; f=XF[z.c,i].copy()
z['rr']=z.dt/z.ds
for t in(1,3,4):
    g=z[z.tf==t]; n=g.j.notna(); g=g[n]; print('ТФ',t,'усі',len(g),g.R.mean().round(3))
    q=g.groupby('yr').j.rank(pct=True)
    for a,b in((0,.33),(.33,.67),(.67,.9),(.9,1)): y=g[(q>a)&(q<=b)]; print(f'   суддя {a:.0%}–{b:.0%} n{len(y)}: ціль {y.R.mean():+.2f}R (t{cl(y.R.values,y.wk.values)[1]:+.1f}) 3R {y.R3.mean():+.2f} 5R {y.R5.mean():+.2f} t{cl(y.R5.values,y.wk.values)[1]:+.1f} роки',y.groupby('yr').R5.mean().round(2).to_dict())
    for a,b in((0,2),(2,4),(4,8),(8,99)): y=g[(g.rr>=a)&(g.rr<b)]; print(f'   відношення ціль/стоп {a}–{b}: n{len(y)} {y.R.mean():+.2f}R t{cl(y.R.values,y.wk.values)[1]:+.1f}',y.groupby('yr').R.mean().round(2).to_dict())
    for n in('s BTC 1д','s рух 7д','s EMA200 4г','p монет росте 1д','n ADX 14' if 'n ADX 14' in NM else 'i n ADX 14','n vol','s дельта 1д'):
        v=f[:,NM.index(n)]; v=pd.Series(v,index=i.index)[g.index]; 
        if n[0]=='s': v=v*g.sd
        if n[0]=='p': v=np.where(g.sd>0,v,1-v); v=pd.Series(v,index=g.index)
        p=v.rank(pct=True); A=g[p>.67];B=g[p<.33]; print(f'   {n:20s} високо {A.R.mean():+.2f} низько {B.R.mean():+.2f} | 23–24 {A.R[A.yr<2025].mean()-B.R[B.yr<2025].mean():+.2f} 25–26 {A.R[A.yr>=2025].mean()-B.R[B.yr>=2025].mean():+.2f}')
