from z21 import *
b2=blk.copy(); b2[:SH][R21==4,1]=0; b5=blk.copy(); b5[:SH][R21==4,1]=.5; Q0=jz.Q15.copy(); D=[]
for by in('hand','24'):
    for mn in((15,30,45,55) if by=='hand' else (0,)):
        if mn>15: idx=np.arange(CL0.shape[1])*12+11+mn//5; ok=idx<P.shape[1]; q=np.full_like(CL0,np.nan); q[:,ok]=P[:,idx[ok],3]; jz.Q15=pd.DataFrame(q.T).ffill().values.T.copy()
        else: jz.Q15=Q0
        for n,b in(('є правило',blk),('пів розміру',b5),('без правила',b2)):
            E=run(.02,by=by,blk=b)[0]; print(f'{by} {mn:2d} хв {n:12s}',' '.join(f'{z}: {100*(at(E,z+1)/at(E,z)-1):+.0f}%/{100*dd(E[YH[z]-h1:min(YH[z+1]-h1,len(E))]):.0f}' for z in Y6),f'| DD {dd(E):.0%} ${1000*E[-1]:,.0f}',flush=True)
            if n!='пів розміру': D.append(np.diff(np.log(E[::168])))
jz.Q15=Q0
x=np.mean([D[i+1]-D[i] for i in range(0,len(D),2)],0); w=x[abs(x)>1e-9]; print('різниця за тиждень t=%.2f'%(x.mean()/x.std()*len(x)**.5),'тижнів із різницею',len(w),'краще без правила %.0f%%'%(100*(w>0).mean()))
R=run(.02,blk=b2); T=np.array(R[2]); hi_=(T[:,0]-T[:,4]).astype(int); g=(R21[hi_]==4)&(T[:,2]<0); ty=np.searchsorted([YH[z] for z in range(2022,2027)],hi_,'right')+2021
for z in(2021,2022,2023,2026): k=g&(ty==z); k.any() and print(z,'SHORT у глибокому ведмедю:',k.sum(),f'плюс {np.mean(T[k,3]>0):.0%} середнє {100*np.mean(T[k,3]/T[k,6]):+.2f}%')
for t,r in((2,.02),(2,.03)): E=run(r,tot=t,blk=b2)[0]; print('межа',t,r,' '.join(f'{z}: {100*(at(E,z+1)/at(E,z)-1):+.0f}%/{100*dd(E[YH[z]-h1:min(YH[z+1]-h1,len(E))]):.0f}' for z in Y6),f'DD {dd(E):.0%} ${1000*E[-1]:,.0f}')
E=run(.02,blk=b2)[0]; print('сейф без правила',safe(E)[-1])
