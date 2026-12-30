from j import *
import os,glob; os.chdir('/home/claude/scalp/ai/v8')
o=np.load('p.npz'); V_=o['V'];E_=o['E'];NM=[str(z) for z in o['NM']];XF=o['X']; YR_=pd.to_datetime(1609459200000+(E_+1)*300000,unit='ms').year.values; H0=(E_[0]+1)//12-1
av=lambda g:sum(np.load(f) for f in sorted(glob.glob(g)))/len(glob.glob(g)); M1=av('Op_all1_*.npy'); M2=av('Op_all2_*.npy'); MB=av('Op_base1_*.npy')
def pq(P1x,q):
    t=np.full(P1x.shape[1],np.nan)
    for y in range(2023,2027): t[YR_==y]=np.nanquantile(P1x[:,YR_==y-1],q) if y>2023 else np.nanquantile(P1x[:,np.where(YR_==y)[0][:2160]],q)
    return t
def ai(P1x,q):
    Se=S.copy(); t=pq(P1x,q); n=min(P1x.shape[1],len(S)-H0)
    for c in range(20): z=Se[H0:H0+n,c]; j=np.where(z>0,P1x[c,:n,0],P1x[c,:n,1]); z[j<t[:n]]=0; Se[H0:H0+n,c]=z
    return Se
iu=U.h.values-H0; ok=(iu>=0)&(iu<XF.shape[1]); ue=np.full(len(U),np.nan); ue[ok]=XF[U.c.values[ok],iu[ok],NM.index('s EMA50 1г')]*U.sd.values[ok]; yu=(pd.to_datetime('2021-01-01')+pd.to_timedelta(U.h,unit='h')).dt.year.values
def ub(q,x=ue):
    k=np.ones(len(U),bool)
    for y in range(2023,2027): p=x[yu==(y-1)]; p=p if np.isfinite(p).sum()>50 else x[yu==y]; t=np.nanquantile(p,q); m=yu==y; k[m]=~(x[m]<t)
    return U[k]
if __name__=='__main__':
    print('пороги сили пробою',[round(float(np.nanquantile(ue[yu==y],.33)),3) for y in range(2022,2027)])
    for nm,M in (('3R-модель',M1),('5R-модель',M2),('середнє',(M1+M2)/2),('без нових індик.',MB)):
        for q in(.95,.97,.98,.99): jv=jev(M,q,E_,V_,YR_); rep3(f'{nm} q{q} т5 лише суддя 0.5%',J(jv,ra=0,rb=0,takeC=5.))
    for nm,M in(('3R',M1),('5R',M2),('сер',(M1+M2)/2)):
        X=np.nanmax(M,3); 
        for q in(.97,.98):
            jv=jev(M,q,E_,V_,YR_); rep3(f'{nm} q{q} разом т5',J(jv,takeC=5.)); rep3(f'  +пробої .33',J(jv,takeC=5.,Ux=ub(.33)))
            for c in(.3,.5,.6): rep3(f'  +пробої .33 +згода {c}',J(jv,takeC=5.,Ux=ub(.33),Se=ai(X,c)))
