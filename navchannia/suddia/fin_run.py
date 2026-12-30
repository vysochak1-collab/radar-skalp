import os,sys; os.environ['G']='p'; sys.argv=['x']
from fin import *; import fin
B=[]
for tk in(1,2):
    for i,b in enumerate(final(3,tk)): b.save_model(f'fin_t{tk}_{i}.txt'); B.append(b)
av=lambda g:sum(np.load(f) for f in g)/len(g); M=av([f'Op_all{t}_{s}.npy' for t in(1,2) for s in(0,1,2)]); m=YR==2026; P=M[:,m]; limit=float(np.nanquantile(P,.97)); consent=float(np.nanquantile(np.nanmax(P,3),.3)); strength=1.80
print('пороги',limit,consent,strength); np.save('limits.npy',[limit,consent,strength]); pack(B,limit,consent,strength,'/home/claude/radar-skalp/app/src/main/assets/suddia.bin')
