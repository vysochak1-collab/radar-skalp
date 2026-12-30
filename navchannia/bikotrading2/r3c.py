from r3 import *
import razom
P2=PU[PU.volr>=2]
def un(*a): x=pd.concat(a); return x.sort_values(['h','volr'],ascending=[True,False]).reset_index(drop=True)
CL0=CL.copy(); Q15=np.full_like(CL,np.nan); idx=np.arange(CL.shape[1])*12+14; ok=idx<P.shape[1]; Q15[:,ok]=P[:,idx[ok],3]; Q15=pd.DataFrame(Q15.T).ffill().values.T.copy()
def hand(*a,**k): razom.CL=Q15; r=go(*a,rest=NIGHT,**k); razom.CL=CL0; return r
def yrs(R): E=R[0]; h0=YH[2023]; return ' '.join(f'{y}: {100*(E[min(YH[y+1]-h0,len(E))-1]/E[YH[y]-h0]-1):+.0f}%' for y in range(2023,2027))+f' DD {100*(1-E/np.maximum.accumulate(E)).max():.0f}%'
if __name__=='__main__':
    S6=mk(P2,'six'); S15=mk(PU[PU.volr>=1.5],'six')
    print('==лише подієві угоди'); rp('пробої 1.8',go(A=False,slB=4,same=3)); rp('проштовх.',go(S6,A=False,slB=4,same=3)); rp('обидві 4/3',go(un(R4,S6),A=False,slB=4,same=3)); rp('обидві 6/4',go(un(R4,S6),A=False,slB=6,same=4)); rp('проштовх об≥1.5',go(S15,A=False,slB=4,same=3))
    for t,f in(('24/7',go),('руками +15 хв, сон 1–9',hand)):
        print('==',t)
        for n,a,kw in(('ШІ',(R4,),dict(B=False)),('ШІ+пробої 1.8',(R4,),{}),('ШІ+проштовх.',(S6,),{}),('ШІ+проштовх. об≥1.5',(S15,),{}),('ШІ+обидві 4/3',(un(R4,S6),),{}),('ШІ+обидві 6/4',(un(R4,S6),),dict(slB=6,same=4)),('ШІ+обидві 6/3',(un(R4,S6),),dict(slB=6,same=3)),('ШІ+обидві 5/4',(un(R4,S6),),dict(slB=5,same=4)),('ШІ+обидві об≥1.5 6/4',(un(R4,S15),),dict(slB=6,same=4))):
            r=f(*a,**{**dict(slB=4,same=3,against=99.),**kw}); rp(n,r); print('        ',yrs(r))
