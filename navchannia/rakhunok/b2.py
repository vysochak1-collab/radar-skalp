from port import *; import itertools
B=dict(slots=8,stop=4,flip=0,ltot=99,lpos=99,risk=.01)
line('основа: 8 поз., стоп 4, вихід 0',sim(**B))
print('== нетто-ліміт'); 
for l in(.3,.5,.75,1): line(f'нетто {l}',sim(**{**B,'lnet':l}))
print('== згладжена відповідь ШІ'); 
def ema(a): 
    X=np.nan_to_num(S.astype('f8')); Y=X.copy()
    for i in range(1,len(X)): Y[i]=a*X[i]+(1-a)*Y[i-1]
    Y[np.isnan(S)]=np.nan; return Y
for a in(.7,.5,.3):
    Y=ema(a); from sim import thr; import sim as sm
    sv=TH[.95]; A=np.abs(Y); t=np.full(len(S),np.inf)
    for y in range(2023,2027): b=A[YH[2023]:YH[y]] if y>2023 else A[YH[2023]:YH[2024]]; t[YH[y]:YH[y+1]]=np.nanquantile(b,.95)
    TH[.95]=t; line(f'згладжування {a}',sim(Sx=Y,**{**B,'lnet':.5})); TH[.95]=sv
print('== поріг + нетто .5')
for q in(.8,.9,.95,.98): line(f'топ {100-100*q:.0f}%',sim(q=q,**{**B,'lnet':.5}))
print('== режим і бік: угоди основи'); E,x,T,h0=sim(**B); r=REG[(T[:,0]-T[:,5]).astype(int)]; R=T[:,3]/T[:,4]; hy=(T[:,0]>=YH[2025])
for k,n in enumerate(('бик біля піку','бик відкат','невизначений','ведмідь','глибокий ведмідь')):
    print(n,'; '.join(f"{a}: "+' / '.join(f'{(m&e).sum()} угод {R[m&e].mean():+.3f}R' if (m&e).sum()>15 else '—' for e in(~hy,hy)) for a,m in(('LONG',(r==k)&(T[:,2]>0)),('SHORT',(r==k)&(T[:,2]<0)))))
print('== гальмо просадки, нетто .5')
for a,b in((.05,.2),(.1,.25),(.1,.4),(.15,.3)): line(f'гальмо {a}–{b}',sim(**{**B,'lnet':.5,'ddstart':a,'ddfull':b}))
print('== денний ліміт збитку'); 
for d in(.02,.03,.05): line(f'стоп на день −{d}',sim(**{**B,'lnet':.5,'daycap':d}))
print('== повний перебір на 23–24')
res=[]
for s,st,f,l,q,ho in itertools.product((3,5,8,12),(2.5,3,4,6),(1,0,-1),(.3,.5,.75,99),(.9,.95),(24,48)):
    R_=sim(q=q,slots=s,stop=st,flip=f,lnet=l,hold=ho,ltot=99,lpos=99,risk=.01); E=R_[0]; k=YH[2025]-h0; a=stat(E[:k]);b=stat(E[k:]); res.append((a[2],a[0]/a[1],b[2],b[0]/b[1],s,st,f,l,q,ho))
res=np.array(res); o=np.argsort(-res[:,0]); print('кращі за Шарпом 23–24:'); 
for i in o[:12]: print(np.round(res[i],2))
print('кореляція якості 23–24 з 25–26:',np.corrcoef(res[:,0],res[:,2])[0,1].round(2)); 
for j,n in((4,'позицій'),(5,'стоп'),(6,'вихід'),(7,'нетто'),(8,'поріг'),(9,'години')): print(n,{float(v):(round(res[res[:,j]==v,0].mean(),2),round(res[res[:,j]==v,2].mean(),2)) for v in np.unique(res[:,j])})
