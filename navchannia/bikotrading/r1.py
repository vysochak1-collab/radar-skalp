from razom import *
print('подій',len(EV),'за правилом',len(R4)); rp('ШІ, цілодобово',go(B=False)); rp('пробій сам 1%',go(A=False,rb=.01)); rp('пробій сам 1%, 2021–22',go(A=False,rb=.01,h0=0),0,P1)
for rb in(.0025,.005,.0075,.01): rp(f'разом, ризик пробою {rb*100}%',go(rb=rb))
for a,b in((4,3),(4,4),(6,4),(6,6),(8,6)): rp(f'місць {a}, в один бік {b}',go(slB=a,same=b))
for t in(2.,3.,4.,5.,8.,99.): rp(f'тейк {t}R',go(takeR=t))
for h in(200,400,800): rp(f'тримати {h} год',go(hold=h))
rp('проти ШІ теж беремо',go(against=99)); rp('без ночі: ШІ',go(B=False,rest=NIGHT)); rp('без ночі: разом',go(rest=NIGHT)); rp('без ночі: разом, лише свіжі до 3 год',go(rest=NIGHT,late=3)); rp('витрати ×4, ніч',go(rest=NIGHT,slip=2e-3)); rp('дві угоди на монету дозволено',go(excl=False))
