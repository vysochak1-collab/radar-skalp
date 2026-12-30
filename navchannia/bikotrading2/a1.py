from st6 import *
print('чистий результат у R: n, виграші, 2021–24 (t), 2025–26 (t)')
for s in NAME:
    for tf in range(5):
        x=d[(d.s==s)&(d.tf==tf)]
        if len(x)<60: continue
        z=[]
        for c in RC:
            r=row(x,c); z.append(' '*11 if r is None else f'{r[2]:+.2f}/{r[4]:+.2f}')
        r=row(x,'r3'); g=((x.r3)/x.risk).mean()
        print(f'{NAME[s]:28s}{TN[tf]:5s} n{len(x):6d} ризик {x.risk.median()*100:4.1f}% вал3R {g:+.2f} |',' '.join(f'{c} {q}' for c,q in zip(RC,z)),f'| t3 {r[3]:+.1f}/{r[5]:+.1f}' if r else '')
