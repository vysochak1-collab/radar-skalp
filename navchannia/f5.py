from f4 import *
# Блок 3: рівні старших періодів. Одиниця відстані — звичний денний рух монети.
TFN=('4г','1д','1т'); S3=[f'{a} {t}' for t in TFN for a in('рівень над/під','дотики над/під','пробій','відбій')]+['минулий місяць діапазон','минулий рік діапазон','цей тиждень діапазон','цей місяць діапазон','цей рік діапазон','рік відкриття','зняття тижня','зняття місяця','зняття року','періоди над/під','збіг рівнів над/під']; U3=[f'рівень поруч {t}' for t in TFN]+['періоди поруч','збіг рівнів']
@nb.njit(cache=True)
def pivots(h,l,k):
    # екстремуми з k свічками по боках; повертає (ціна, свічка, на якій підтверджено)
    p=[];t=[]
    for j in range(k,len(h)-k):
        if not(np.isfinite(h[j-k]) and np.isfinite(h[j]) and np.isfinite(h[j+k])): continue
        a=True;b=True
        for g in range(1,k+1):
            if h[j-g]>h[j] or h[j+g]>h[j]: a=False
            if l[j-g]<l[j] or l[j+g]<l[j]: b=False
        if a: p.append(h[j]);t.append(j+k)
        if b: p.append(l[j]);t.append(j+k)
    return np.array(p),np.array(t)
@nb.njit(cache=True)
def zones(o,h,l,c,sd,rows,P,T,win,last,ut,col,allv,out,U,near):
    # last[i] — остання завершена свічка цього періоду на кінець години i; рівні не старші за win свічок
    a=0;n=len(T)
    for q in range(len(rows)):
        i=rows[q]; e=last[i]; p=c[i]; A=p*sd[i]
        if e<0 or not(A>0) or i<30: continue
        while a<n and T[a]<e-win: a+=1
        du=dd=1e9; cu=cd=br=rj=0; k=a
        c24=c[i-24]; l4=min(l[i],l[i-1],l[i-2],l[i-3]); h4=max(h[i],h[i-1],h[i-2],h[i-3]); o4=o[i-3]
        while k<n and T[k]<=e:
            L=P[k]; z=(L-p)/A
            if z>0:
                du=min(du,z); cu+=z<2*ut
                if h4>L and o4<L: rj-=1
                if c24>L: br-=1
            else:
                dd=min(dd,-z); cd+=-z<2*ut
                if l4<L and o4>L: rj+=1
                if c24<L: br+=1
            if abs(z)<.5: near[q,0 if z>0 else 1]+=1
            k+=1
        eu=np.exp(-du/ut); ed=np.exp(-dd/ut); out[q,col]=eu-ed; out[q,col+1]=(cu-cd)/3.; out[q,col+2]=max(-3.,min(3.,br/2.)); out[q,col+3]=max(-2.,min(2.,rj/2.)); U[q,col//4]=max(eu,ed)
def block3(P,h0,rows,sg):
    n=len(P); o,h,l,c=P[:,0],P[:,1],P[:,2],P[:,3]; T=h0+np.arange(n)+(1609459200//3600); sd=sg*np.sqrt(24); S=np.full((len(rows),len(S3)),np.nan); U=np.full((len(rows),len(U3)),np.nan); near=np.zeros((len(rows),2)); rows=rows.astype(np.int64)
    def grp(key):    # період → H,L,O та індекс періоду для кожної години
        k0=key[0]; k=(key-k0).astype(np.int64); m=k[-1]+1; H=np.full(m,np.nan);L=H.copy();O=H.copy(); f=np.isfinite(c); H_=pd.Series(h[f]).groupby(k[f]).max(); H[H_.index]=H_.values; L_=pd.Series(l[f]).groupby(k[f]).min(); L[L_.index]=L_.values; O_=pd.Series(o[f]).groupby(k[f]).first(); O[O_.index]=O_.values; return k,H,L,O
    day=T//24; date=day.astype('datetime64[D]'); K={'4':T//4,'d':day,'w':(day+3)//7,'m':date.astype('datetime64[M]').astype(int),'y':date.astype('datetime64[Y]').astype(int)}; G={a:grp(v) for a,v in K.items()}
    for j,(a,k_,win,ut) in enumerate((('4',3,480,.5),('d',3,400,1.),('w',2,56,2.))):
        k,H,L,_=G[a]; p,t=pivots(H,L,k_); done=np.where(np.r_[k[1:]!=k[:-1],False],k,k-1); 
        if len(p): zones(o,h,l,c,sd,rows,p,t,win,done,ut,4*j,0,S,U,near)
    i=rows; box=lambda a,b:np.clip(2*((c[i]-a)/(b-a+1e-300)-.5),-4,4); prev=lambda x,k:np.where(k[i]>0,x[np.maximum(k[i]-1,0)],np.nan)
    ch=pd.Series(h);cl=pd.Series(l); cur=lambda k:(ch.groupby(k).cummax().values[i],cl.groupby(k).cummin().values[i])
    km,Hm,Lm,_=G['m'];ky,Hy,Ly,Oy=G['y'];kw,Hw,Lw,_=G['w']; pm=(prev(Lm,km),prev(Hm,km));py=(prev(Ly,ky),prev(Hy,ky));pw=(prev(Lw,kw),prev(Hw,kw)); S[:,12]=box(*pm);S[:,13]=box(*py)
    cw=cur(kw);cm=cur(km);cy=cur(ky); S[:,14]=box(cw[1],cw[0]);S[:,15]=box(cm[1],cm[0]);S[:,16]=box(cy[1],cy[0]); doy=(date-date.astype('datetime64[Y]').astype('datetime64[D]')).astype(int)[i]; S[:,17]=np.log(c[i]/Oy[ky[i]])/(sd[i]*np.sqrt(doy+1))
    l24=cl.rolling(24,min_periods=1).min().values[i];h24=ch.rolling(24,min_periods=1).max().values[i]
    for j,(a,b) in enumerate((pw,pm,py)): S[:,18+j]=((l24<a)&(c[i]>a)).astype(float)-((h24>b)&(c[i]<b)).astype(float)
    kd,Hd,Ld,Od=G['d']; LV=np.stack([prev(Hd,kd),prev(Ld,kd),*pw,*pm,*py,G['w'][3][kw[i]],G['m'][3][km[i]],Oy[ky[i]]],1); z=(LV/c[i][:,None]-1)/sd[i][:,None]; up=np.nanmin(np.where(z>0,z,1e9),1);dn=np.nanmin(np.where(z<=0,-z,1e9),1); S[:,21]=np.exp(-up)-np.exp(-dn); U[:,3]=np.maximum(np.exp(-up),np.exp(-dn))
    nu=near[:,0]+np.nansum((z>0)&(z<.5),1); nd=near[:,1]+np.nansum((z<=0)&(z>-.5),1); S[:,22]=(nu-nd)/4; U[:,4]=(nu+nd)/6
    return np.nan_to_num(np.clip(S,-8,8)).astype('f2'),np.nan_to_num(np.clip(U,-8,8)).astype('f2')
if __name__=='__main__':
    Z=np.load('m20.npz'); c,h=Z['c'],Z['h']; S=np.zeros((len(c),len(S3)),'f2');U=np.zeros((len(c),len(U3)),'f2')
    for i,k in enumerate(T20): m=np.flatnonzero(c==i); X=mexc(k)['P']; S[m],U[m]=block3(X,0,h[m],sig(X))
    np.savez('m20_3.npz',S=S,U=U); A=np.c_[S,U].astype('f4'); print(dict(zip(S3+U3,zip(np.round((A==0).mean(0),2),np.round(A.std(0),2)))),flush=True)
    use=json.load(open('use.json')); c=np.load('z_c.npy');h=np.load('z_h.npy'); S=np.zeros((len(c),len(S3)),'f2');U=np.zeros((len(c),len(U3)),'f2')
    for i,k in enumerate(use): m=np.flatnonzero(c==i); X=arch(k+'USDT' if not k.endswith('USDT') else k)['P']; S[m],U[m]=block3(X,-OFF,h[m]+OFF,sig(X))
    np.save('z_S3.npy',S);np.save('z_U3.npy',U); print('архів',S.shape,flush=True)
