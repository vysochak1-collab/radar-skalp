import os,sys; os.environ['G']='p'; sys.argv=['x']
from fin import *
B=[lgb.Booster(model_file=f'fin_t{t}_{i}.txt') for t in(1,2) for i in range(3)]; l=np.load('limits.npy'); pack(B,.60,float(l[1]),1.80,'/home/claude/radar-skalp/app/src/main/assets/suddia.bin')
