import subprocess,pandas as pd,numpy as np,runpy
E=runpy.run_path('w1.py',run_name='x'); import glob,os
seen=set(open('seen.txt').read().split()); A=[]
for fn in sorted(glob.glob('out/*.npz')):
    if os.path.basename(fn) in seen: continue
    try: x=np.load(fn)['x'].astype('f8')
    except Exception: continue
    c,d=os.path.basename(fn)[:-4].split('_'); y=E['ev'](x,15.,60.,.0006)
    if len(y): z=pd.DataFrame(y,columns=E['CC']); z['c']=c; z['d']=d; A.append(z)
a=pd.concat(A); a.to_parquet('w4.parquet'); print('нових монето-днів',len(A))
def cl(z,k): g=z.groupby('d')[k].agg(['sum','size']); u=z[k].mean(); return u,u/(np.sqrt(((g['sum']-u*g['size'])**2).sum())/len(z)+1e-9)
def sh(n,z,s=1): print(f'{n:60s} n{len(z):5d}',' '.join(f'{k} {s*cl(z,k)[0]:+.1f}(t{s*cl(z,k)[1]:+.1f})' for k in('f60','f300','f1800','f7200')),'| угоди 0.6% {:+.1f} 1.2% {:+.1f}'.format(z.t6.mean(),z.t12.mean()))
sh('відбиття від лімітки, усі',a[a.typ==1]); sh('Г1: лімітка + купці вже з нами (дельта ≥ +0.2)',a[(a.typ==1)&(a.dl>=.2)]); sh('айсберг',a[a.typ==2]); sh('переставляш',a[a.typ==3]); sh('лімітку з\'їли → за рухом',a[a.typ==4]); z=a[(a.typ==4)&(a.age>=600)&(a.k>=30)]; sh('Г2: стару лімітку (≥10 хв, ≥30×) з\'їли → ПРОТИ руху',z,-1); sh('контроль',a[a.typ==5])
