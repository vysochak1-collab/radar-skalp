from z21 import *
V={'зараз (заборона)':1.,'пів розміру':.5,'чверть заборони (75%)':.25,'повний розмір':0.}
def mk_(v): b=blk.copy(); b[:SH][R21==4,1]=v; return b
for t,r in((99,.01),(99,.015),(99,.02),(99,.03),(2,.02),(2,.03)):
    print('==', 'без межі' if t>9 else f'межа {t}',f'{r:.1%}')
    for n,v in V.items():
        E,X_,T=run(r,tot=t,blk=mk_(v)); T=np.array(T); s_=safe(E)[-1][0]; ty=np.searchsorted([YH[z] for z in range(2022,2027)],T[:,0],'right')+2021; rr=np.diff(np.log(E[::24]))
        print(f'{n:22s}',' '.join(f'{z}: {100*(at(E,z+1)/at(E,z)-1):+.1f}%/{100*dd(E[YH[z]-h1:min(YH[z+1]-h1,len(E))]):.0f}' for z in Y6),f'| DD {dd(E):.1%} Ш {rr.mean()/rr.std()*365**.5:.2f} ${1000*E[-1]:,.0f} сейф ${s_:,.0f} угод',len(T),flush=True)
print('частка часу в глибокому ведмедю',{z:f'{np.mean(R21[YH[z]:min(YH[z+1],SH)]==4):.0%}' for z in Y6})
R=run(.02,blk=mk_(.5)); T=np.array(R[2]); hi_=(T[:,0]-T[:,4]).astype(int); g=(R21[hi_]==4)&(T[:,2]<0); ty=np.searchsorted([YH[z] for z in range(2022,2027)],hi_,'right')+2021
for z in Y6: k=g&(ty==z); k.any() and print(z,'таких SHORT',k.sum(),f'плюс {np.mean(T[k,3]>0):.0%}, внесок {100*np.sum(T[k,3]/T[k,6]):+.1f}% рахунку')
