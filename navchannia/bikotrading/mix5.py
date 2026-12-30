from pb import *
h0=YH[2023]; E1,X1,T1,_=sim(**C1()); 
print('ШІ 1%          ',fm(st2(E1,h0,P1[1:])))
r1=np.diff(np.log(E1)); m=FL['обсяг x2 і 2+ дотики'](d); z=d.z.values
def mixr(E2,k=1.): r=np.exp(r1)-1; q=np.exp(np.diff(np.log(E2)))-1; n=min(len(r),len(q)); return np.concatenate([[1],np.cumprod(1+r[:n]+k*q[:n])]),np.corrcoef(pd.Series(r[:n]).rolling(24).sum()[24::24],pd.Series(q[:n]).rolling(24).sum()[24::24])[0,1]
for nm,mm in(('обсяг+2 дотики',m),('  не проти сильного ШІ',m&~(z<-4)),('  не проти ШІ (z>−1)',m&~(z<-1)),('2+ дотики',FL['2+ дотики'](d)),('  не проти сильного ШІ ',FL['2+ дотики'](d)&~(z<-4)),('обсяг x2',FL['обсяг x2'](d)),('  не проти сильного ШІ  ',FL['обсяг x2'](d)&~(z<-4))):
    for ex in('тейк 5R','тейк 3R','без тейка'):
        Ef,Xf,Tf=bk(mm,ex,h0=0); a=stat(Ef[:YH[2023]]); E2,X2,T2=bk(mm,ex,h0=h0); b=st2(E2,h0,P1[1:]); M,c=mixr(E2,.5); print(f'{nm:24s} {ex:10s} сам 1%: 21–22 {100*a[0]:+.0f}% Ш{a[2]:.1f} |',' '.join(f'{100*x[1]:+.0f}%/п{100*x[2]:.0f} Ш{x[3]:.1f}' for x in b),f'| ШІ 1% + пробій 0.5%:',' '.join(f'{100*x[1]:+.0f}%/п{100*x[2]:.0f} Ш{x[3]:.1f}' for x in st2(M,h0,P1[1:])),f'| кор {c:+.2f} угод/міс {len(T2)/48:.0f}',flush=True)
E2,X2,T2=bk(m&~(z<-4),'тейк 5R',h0=h0)
for k in(0,.25,.5,.75,1.,1.5): M,_=mixr(E2,k); print('частка ризику пробою',k,fm(st2(M,h0,P1[1:])))
e1=np.interp(np.linspace(0,1,1),[0,1],[0,1])
for y in range(2023,2027): a=YH[y]-h0;b=min(YH[y+1]-h0,len(E1)-1); M,_=mixr(E2,.5); print(y,'ШІ %+.0f%%'%(100*(E1[b]/E1[a]-1)),'пробій 1%% %+.0f%%'%(100*(E2[b]/E2[a]-1)),'разом %+.0f%%'%(100*(M[b]/M[a]-1)))
