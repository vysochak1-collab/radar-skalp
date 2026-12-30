from pb import *
C=[]
for (tn,tf),(fn,ff),ex in itertools.product({'4 год':[3],'1 день':[4],'4 год + 1 день':[3,4]}.items(),FL.items(),EXI):
    m=ff(d)&d.tf.isin(tf); E,X,T=bk(m,ex); o=st2(E,0,[('21–24',2021,2025),('25–26',2025,2027)]); C.append((o[0][3],o[1][3],tn,fn,ex,o,len(T)))
C.sort(key=lambda x:-x[0]); a=np.array([[x[0],x[1]] for x in C]); print('усіх налаштувань',len(C),'| Шарп > 0: 21–24',(a[:,0]>0).mean().round(2),'25–26',(a[:,1]>0).mean().round(2),'| медіана',np.median(a,0).round(2),'| кореляція періодів',np.corrcoef(a.T)[0,1].round(2))
for x in C[:12]+C[-4:]: print(f'{x[2]:15s} {x[3]:24s} {x[4]:11s}',fm(x[5]),'угод',x[6])
