from f5 import *; from data import *; import sys; sys.path.insert(0,'/home/claude/scalp/ai'); from knn import cl
Z=np.load('m20.npz'); y=Z['y']; s=Z['s']; h=Z['h']; c=Z['c']; q=np.load('m20_3.npz'); S=q['S'].astype('f4'); yr=2021+h//8766
def ev(n,x,m=None):
    k=(x!=0) if m is None else m; g=np.sign(x[k]); o=[]
    for hi,H_ in((1,4),(3,24)): u=g*y[k,hi]; a,t=cl(u.astype('f8'),h[k]//168); o.append(f'{H_}г: {100*(u>0).mean():.1f}% {a:+.1f}бп t{t:+.1f}')
    late=k&(yr>=2025); u=np.sign(x[late])*y[late,3]; print(f'{n:44s} n={k.sum():6d} | {" | ".join(o)} | 2025–26, 24г {u.mean():+.1f}' if late.any() else '')
I=S3.index
for t,n in(('4г','4 год'),('1д','день'),('1т','тиждень')): ev(f'відбій від рівня, {n}',S[:,I(f'відбій {t}')]); ev(f'пробій рівня за добу, {n}',S[:,I(f'пробій {t}')]); ev(f'ближчий рівень тягне ціну, {n}',S[:,I(f'рівень над/під {t}')],np.abs(S[:,I(f'рівень над/під {t}')])>.5)
for n in('зняття тижня','зняття місяця','зняття року'): ev(n+' (повернення)',S[:,I(n)])
for n,t in(('минулий місяць діапазон','вище/нижче минулого місяця'),('минулий рік діапазон','вище/нижче минулого року')): x=S[:,I(n)]; ev(t+' (за рухом)',x,np.abs(x)>1)
x=S[:,I('збіг рівнів над/під')]; ev('скупчення рівнів притягує',x,np.abs(x)>=1); ev('ціна далі від відкриття року (за рухом)',S[:,I('рік відкриття')],np.abs(S[:,I('рік відкриття')])>1)
