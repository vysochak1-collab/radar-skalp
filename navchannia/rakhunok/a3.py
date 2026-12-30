from sim import *
print('== вихід за ШІ: стоп і поріг, 48 год')
for st in(1.5,2,2.5,3,4,6):
    for f in(1,0,-1,-2): show(f'стоп {st}σ, вихід при {f:+d}',run(hold=48,stop=st,flip=f),st)
print('== довше тримати, стоп 3')
for H in(24,36,48,72,96): show(f'{H} год, вихід −2',run(hold=H,stop=3,flip=-2),3)
print('== з відкатом, стоп 3, 48 год, вихід −2')
for pl in(0,.2,.3,.5,.75,1): 
    for w in(12,24,48): 
        if pl or w==12: show(f'відкат {pl}σ, чекати {w//12} год',run(hold=48,stop=3,flip=-2,pull=pl,pw=w),3)
print('== сила сигналу, стоп 3, вихід −2, 48 год')
for q in(.8,.9,.95,.98): show(f'найсильніші {100-100*q:.0f}%',run(q=q,hold=48,stop=3,flip=-2),3)
print('== тейк або трейлінг поверх виходу за ШІ')
for t in(2,3,4,6,8): show(f'тейк {t}σ',run(hold=48,stop=3,flip=-2,take=t),3)
for a,d in((3,3),(4,3),(4,4),(2,4)): show(f'трейлінг з {a}, відступ {d}',run(hold=48,stop=3,flip=-2,act=a,dist=d),3)
for b in(1,2,3): show(f'беззбиток після {b}σ',run(hold=48,stop=3,flip=-2,be=b),3)
print('== 7 монет'); show('7: 48 год, стоп 3, −2',run(coins=[2,3,11,12,13,14,15],hold=48,stop=3,flip=-2),3); show('7: база',run(coins=[2,3,11,12,13,14,15]),2)
O=run(hold=48,stop=3,flip=-2); h=O[:,2].astype(int); y=np.searchsorted([YH[k] for k in range(2022,2028)],h,'right')+2021
for Y in range(2023,2027): r=O[y==Y,0]*1e4; print(Y,len(r),f'{100*(r>0).mean():.0f}% {r.mean():+.1f}бп медіана годин {np.median(O[y==Y,6]):.0f}, вікова {np.bincount(O[y==Y,7].astype(int),minlength=5)}')
w=O[:,0]>0; print('RR',O[w,0].mean()/-O[~w,0].mean(),'топ 10% угод дають',np.sort(O[:,0])[::-1][:len(O)//10].sum()/O[:,0].sum())
