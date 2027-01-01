import io,contextlib,sys
with contextlib.redirect_stdout(io.StringIO()): from z0 import *
sys.path.insert(0,'/home/claude/scalp/ai/v3'); V3='/home/claude/scalp/ai/v3/'
# --- оцінки ШІ 2021–2022 у тому самому масштабі, що й далі
sd_={k:[np.load(V3+f'ex_{k}2.npz')[q].std() for q in 'NT'] for k in 'AC'}; S21=S.copy().astype('f8'); th=TH[.95].copy().astype('f8')
C1,C2_,A2=(np.load(V3+f'e21_{t}.npz') for t in('C_2021','C_2022','A_2022')); sc=lambda e,k,x='':e['N'+x]/sd_[k][0]+e['T'+x]/sd_[k][1]
S21[C1['h'],C1['c']]=2*sc(C1,'C'); m=C2_['h']<SH; S21[C2_['h'],C2_['c']]=sc(C2_,'C')+sc(A2,'A')
th[:YH[2022]]=np.quantile(abs(2*sc(C1,'C','c')),.95); a=abs(S21[:YH[2022]]); th[YH[2022]:YH[2023]]=np.nanquantile(a,.95)
# --- режим ринку за повною історією BTC з 2016
B_=np.load(V3+'a/BTCUSDT.npz')['P']; OFF=(1609459200-1451606400)//3600; c_=pd.Series(B_[:,3]).ffill().values; hi_=pd.Series(B_[:,1]).fillna(pd.Series(c_)).values; nd=len(c_)//24; dc=c_[:nd*24].reshape(nd,24)[:,-1]; dh=np.nanmax(hi_[:nd*24].reshape(nd,24),1); m2=pd.Series(dc).rolling(200).mean().values; t3=pd.Series(dh).rolling(365,min_periods=200).max().values
i=np.arange(OFF,OFF+YH[2023]); dd_=i//24-1; cc=c_[i]; top=np.fmax(t3[dd_],cc); x=1-cc/top; rg=np.where(cc>=m2[dd_],np.where(x<.1,0,1),np.where(x>.5,4,np.where(x>.2,3,2))); R21=REG.copy(); q=np.arange(YH[2022],YH[2023]); print('режим збігся зі старим у 2022:',(rg[q]==REG[q]).mean().round(3)); R21[:YH[2023]]=rg
blk=np.zeros((SH+2,2)); blk[:SH][R21==4,1]=1; blk[:SH][R21==2]=1
# --- суддя 2022 (поріг з перших 90 днів, торгує після них)
J22=(np.load('J22_1.npy')+np.load('J22_2.npy'))/2; te=np.where(YR_==2022)[0]; STP=np.array([.35,.6,1.,1.7,3.]); hh_=(E_+1)//12-1; t0_=np.nanquantile(J22[:,:2160],.97); c,t,s,a_=np.where(J22[:,2160:]>=t0_); t=te[t+2160]; sd=1.-2*s; h=hh_[t]; e=np.c_[h,c,sd,CL0[c,h]*(1-sd*V_[c,t]*STP[a_]),J22[c,t-te[0],s,a_]].astype('f8'); e=e[np.isfinite(e).all(1)]; e=e[np.lexsort((-e[:,4],e[:,0]))]; jv21=np.r_[e,jv]
X22=np.nanmax(J22,3); v0=np.nanquantile(X22[:,:2160],.3); Se=ai(X,.3).astype('f8'); Se[:YH[2023]]=S21[:YH[2023]]; n=len(te)
for c in range(20): z=Se[hh_[te],c]; j=np.where(z>0,X22[c,:,0],X22[c,:,1]); z[(j<v0)&(np.arange(n)>=2160)]=0; Se[hh_[te],c]=z
# --- пробої: фільтр сили для 2022 за порогом 2021, у 2021 без фільтра
u=ub(.33); k=np.ones(len(U),bool); k[(yu==2022)&(ue<np.nanquantile(ue[yu==2021],.33))]=0; Ux=pd.concat([U[k&(yu<2023)],u[u.h>=YH[2023]]]).sort_values(['h','volr'],ascending=[True,False]).reset_index(drop=True)
jz.S=S21; jz.TH={.95:th}; h1=YH[2021]
kw=dict(blk=blk,order=(0,2,1),takeC=5.,Ux=Ux,Se=Se,h0=h1)
def run(r,by='hand',**z): return jz.J(jv21,ra=r,rb=r/2,rc=r/2,by=by,**{**kw,**z})
dd=lambda E:(1-E/np.maximum.accumulate(E)).max(); at=lambda E,y:E[min(YH[y]-h1,len(E)-1)]
Y6=range(2021,2027); mh=[int((q-pd.Timestamp('2021-01-01')).total_seconds()//3600) for q in pd.date_range('2021-01-01','2027-01-01',freq='MS')]
def safe(E,cash=1000.):
    w=cash;s=0.;L=[]
    for i in range(72):
        g=w; w*=E[min(mh[i+1],len(E)-1)]/E[min(mh[i],len(E)-1)]; t=max(0.,w-g)*.6; w-=t; s+=t
        if i%12==11: L.append((w+s,s)); z=s*.7; w+=z; s-=z
    return L
def show(nm,R):
    E,Xx,T=R; T=np.array(T); y=[at(E,z+1)/at(E,z)-1 for z in Y6]; d=[dd(E[YH[z]-h1:min(YH[z+1]-h1,len(E))]) for z in Y6]; ty=np.searchsorted([YH[z] for z in range(2022,2027)],T[:,0],'right')+2021; mo=np.array([E[min(mh[i+1],len(E)-1)]/E[min(mh[i],len(E)-1)]-1 for i in range(72)]); rr=np.diff(np.log(E[::24]))
    print(nm,' '.join(f'{z}: {100*a:+.0f}% (DD {100*b:.0f}%, {int((ty==z).sum())} уг.)' for z,a,b in zip(Y6,y,d)),f'\n     разом $1000 → ${1000*E[-1]:,.0f} | просадка {dd(E):.0%} | Шарп {rr.mean()/rr.std()*365**.5:.2f} | міс. у плюс {(mo>0).mean():.0%}, гірший {mo.min():+.0%} | сейф: ${safe(E)[-1][0]:,.0f} по роках {[round(a) for a,_ in safe(E)]}'); return E,T,ty
if __name__=='__main__':
    print('монет із цінами за роками',[int(np.isfinite(S21[YH[z]:min(YH[z+1],SH)]).any(0).sum()) for z in Y6],'пороги ШІ',[round(float(th[YH[z]+10]),2) for z in Y6],'режими 2021/22',[np.bincount(R21[YH[z]:YH[z+1]].astype(int),minlength=5) for z in(2021,2022)])
    b=go('контроль: 2023+ як раніше') if 0 else None
    for r in(.01,.015,.02,.03): show(f'== без межі, ризик {r:.1%}',run(r))
    for r in(.02,.03,.05): show(f'== межа 2, ризик {r:.1%}',run(r,tot=2))
    E,T,ty=show('== 24/7, 2%',run(.02,by='24')); E,T,ty=show('== повтор 2%',run(.02))
    for z in Y6:
        for k,n in((0,'ШІ'),(1,'пробої'),(2,'суддя')): w=T[(ty==z)&(T[:,7]==k)]; len(w) and print('  ',z,n,len(w),f'плюс {np.mean(w[:,3]>0):.0%}, середнє {100*np.mean(w[:,3]/w[:,6]):+.2f}% рахунку')
