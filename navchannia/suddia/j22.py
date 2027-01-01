# Суддя для 2022 року: навчений лише на 2021
import os,sys; os.environ['G']='p'; from o2 import *
te=np.where(YR==2022)[0]
for tk in(1,2):
    Q=0
    for sd in(0,1,2): z0=time.time(); b=one(2022,sd,tk); Q=Q+predict(b,te)/3; print(tk,sd,round(time.time()-z0),flush=True)
    np.save(f'J22_{tk}.npy',Q)
