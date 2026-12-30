from sim import *
print('== час утримання, без стопа (4σ аварійний)')
for H in(2,4,8,12,24,48,72): show(f'тримати {H} год',run(hold=H,stop=4*max(1,(H/4)**.5)),1)
print('== стоп (4 год / 24 год)')
for H in(4,24):
    for st in(.5,.75,1,1.5,2,3,4): show(f'{H} год, стоп {st}σ',run(hold=H,stop=st),st)
print('== тейк, 24 год, стоп 2σ')
for tk in(.5,1,1.5,2,3,4,6): show(f'тейк {tk}σ',run(hold=24,stop=2,take=tk),2)
print('== тейк при 4 год, стоп 2')
for tk in(1,1.5,2,3): show(f'4г тейк {tk}σ',run(hold=4,stop=2,take=tk),2)
print('== трейлінг, 48 год, стоп 2σ')
for a in(1,1.5,2,3):
    for d in(.75,1,1.5,2,3): 
        if d<=a+1: show(f'трейлінг з {a}σ, відступ {d}σ',run(hold=48,stop=2,act=a,dist=d),2)
print('== беззбиток')
for b in(.5,1,1.5): show(f'бу після {b}σ, 24 год',run(hold=24,stop=2,be=b),2)
print('== вихід, коли ШІ передумав')
for f in(0,-1,-2,-4): 
    for H in(12,24,48): show(f'до {H} год, вихід при силі {f} проти',run(hold=H,stop=2.5,flip=f),2.5)
print('== вхід на відкаті (ліміт), 4 і 8 год')
for H in(4,8,24):
    for pl in(.1,.2,.3,.5,.75,1.):
        for w in(12,24): show(f'{H}г, відкат {pl}σ, чекати {w//12} год',run(hold=H,stop=2,pull=pl,pw=w),2)
print('== вихід, якщо за 1 год мінус'); 
for k in(-.5,-.2,0): show(f'закрити, якщо через 1 год гірше {k}σ',run(chk=k),2)
