from port import *
line('база 1.5: 1 позиція, 4 год, стоп 2',sim(slots=1,stop=2,flip=-99,hold=4,risk=.01))
print('== кількість позицій, ризик 1% на угоду')
for n in(1,2,3,5,8,12,20): line(f'{n} позицій',sim(slots=n,ltot=99,lpos=99))
print('== поріг сигналу (5 поз.)')
for q in(.8,.9,.95,.98): line(f'топ {100-100*q:.0f}%',sim(q=q,ltot=99,lpos=99))
print('== стоп');
for st in(1.5,2,3,4,6): line(f'стоп {st}σ',sim(stop=st,ltot=99,lpos=99))
print('== вихід ШІ');
for f in(2,1,0,-1,-2,-4): line(f'вихід {f}',sim(flip=f,ltot=99,lpos=99))
print('== докупка на відкаті')
for ad in(.5,.75,1,1.5):
    for z in(1,2): line(f'докупка на −{ad}σ, ×{z}',sim(add=ad,addsz=z,addw=12,ltot=99,lpos=99))
print('== заміна слабкої позиції сильнішою')
for r in(3,5,7): line(f'заміна, якщо сильніше на {r}',sim(rot=r,ltot=99,lpos=99))
print('== ліміт одного напрямку')
for l in(.5,1,1.5,2,3): line(f'нетто ≤ {l}×',sim(lnet=l,ltot=99,lpos=99))
print('== сильніші — більше'); 
for s in(.5,1,2): line(f'надбавка {s}',sim(strong=s,ltot=99,lpos=99))
print('== пауза після виходу з монети')
for s in(4,12,24): line(f'пауза {s} год',sim(coolh=s,ltot=99,lpos=99))
