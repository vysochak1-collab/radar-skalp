from f3 import *; import numba as nb
# Блок 2: режим ринку, сесії, рівні, ліквідність, оцінка зон ліквідацій. s — перевертаються разом із графіком, u — ні.
S2='BTC до 200д|BTC 30д|BTC 90д|BTC 180д|BTC у річному діапазоні|монета до 200д|монета 30д|монета 90д|монета у річному діапазоні|ширина 50д|Азія рух|Лондон рух|НьюЙорк рух|азійський діапазон|зняття азійського|день відкриття|тиждень відкриття|місяць відкриття|вчора діапазон|вчора зняття|минулий тиждень діапазон|POC|зона вартості|обсяг над/під|вузол над/під|ліквідність над/під|ліквідність кількість|ліквідації 1%|ліквідації 3%|ліквідації 6%'.split('|')
U2='BTC режим волатильності|BTC просадка від піку|BTC від дна|сесія Азія|сесія Лондон|сесія НьюЙорк|перетин|вихідні|від відкриття Лондона|від відкриття НьюЙорка|ширина Азії|ліквідність поруч|ліквідації поруч|ширина зони вартості'.split('|')
def dst(day,eu):   # чи діє літній час у цей день (дні від 1970)
    y=(np.array(day,'datetime64[D]').astype('datetime64[Y]')); m=lambda k:(y.astype('datetime64[M]')+k).astype('datetime64[D]')
    def last_sun(k): e=m(k+1)-1; w=(e.astype(int)+3)%7; return e-((w+1)%7)
    def nth_sun(k,n): b=m(k); w=(b.astype(int)+3)%7; return b+((6-w)%7)+7*(n-1)
    D_=np.array(day,'datetime64[D]'); return ((D_>=last_sun(2))&(D_<last_sun(9))) if eu else ((D_>=nth_sun(2,2))&(D_<nth_sun(10,1)))
def clock(n,h0):   # для кожної закритої години j: момент відповіді T=j+1
    T=h0+np.arange(n)+1; ut=T+(1609459200//3600); day=ut//24; hr=ut%24; ld=8-dst(day,True).astype(int); ny=14-dst(day,False).astype(int); return T,ut,day,hr,ld,ny     # NY відкриття 9:30 → година, що містить відкриття, 14:30/13:30 UTC
@nb.njit(cache=True)
def levels(o,h,l,c,v,atr,sg,rows,out):
    # out: POC, VA-позиція, обсяг над/під, вузол, ліквідність, кількість, ліквідації ×3 | ліквідність поруч, ліквідації поруч, ширина VA
    lev=np.array([10.,25.,50.,100.]); wt=np.array([.25,.35,.25,.15]); hist=np.zeros(60)
    for q in range(len(rows)):
        i=rows[q]; a=max(0,i-719); p=c[i]; A=atr[i]
        if not(A>0) or i-a<300: continue
        # профіль обсягу за 30 днів: 60 кошиків між мінімумом і максимумом
        lo=1e300;hi=-1e300
        for j in range(a,i+1): lo=min(lo,l[j]);hi=max(hi,h[j])
        if not(hi>lo): continue
        hist[:]=0; w=(hi-lo)/60; tot=0.
        for j in range(a,i+1): b=min(59,int(((h[j]+l[j]+c[j])/3-lo)/w)); hist[b]+=v[j]; tot+=v[j]
        if tot<=0: continue
        m=0
        for b in range(60):
            if hist[b]>hist[m]: m=b
        s=hist[m]; x=m;y=m
        while s<.7*tot:
            L=hist[x-1] if x>0 else -1.; R=hist[y+1] if y<59 else -1.
            if R>=L: y+=1; s+=R
            else: x-=1; s+=L
        val=lo+x*w; vah=lo+(y+1)*w; out[q,0]=np.log(p/(lo+(m+.5)*w))/(sg[i]*27); out[q,1]=2*((p-val)/(vah-val)-.5); out[q,11]=np.log(vah/val)/(sg[i]*27)
        up=dn=0.; nu=nd=1e9; av=tot/60; pb=(p-lo)/w
        for b in range(60):
            z=(b+.5-pb)*w/A
            if 0<z<8: up+=hist[b]
            elif -8<z<0: dn+=hist[b]
            if hist[b]>1.5*av:
                if z>0: nu=min(nu,z)
                else: nd=min(nd,-z)
        out[q,2]=2*(up-dn)/(up+dn+1e-300); out[q,3]=np.exp(-nu/4)-np.exp(-nd/4)
        # незняті екстремуми (5 свічок по боках) за 500 годин
        mh=-1e300; ml=1e300; bu=bd=1e9; cu=cd=0; a5=max(5,i-499)
        for j in range(i,a5-1,-1):
            if j<=i-5:
                t=True;k=True
                for g in range(1,6):
                    if h[j-g]>h[j] or h[j+g]>h[j]: t=False
                    if l[j-g]<l[j] or l[j+g]<l[j]: k=False
                if t and mh<h[j] and h[j]>p: z=(h[j]-p)/A; bu=min(bu,z); cu+=z<6
                if k and ml>l[j] and l[j]<p: z=(p-l[j])/A; bd=min(bd,z); cd+=z<6
            mh=max(mh,h[j]); ml=min(ml,l[j])
        eu=np.exp(-bu/3) if bu<1e8 else 0.; ed=np.exp(-bd/3) if bd<1e8 else 0.; out[q,4]=eu-ed; out[q,5]=(cu-cd)/3; out[q,9]=eu+ed
        # оцінка ліквідацій: входи за 7 днів × типові плечі, крім рівнів, які ціна вже пройшла
        mh=-1e300; ml=1e300; U1=U3=U6=D1=D3=D6=0.; tv=0.
        for j in range(i,max(0,i-167)-1,-1):
            e=(h[j]+l[j]+c[j])/3
            for g in range(4):
                sL=e*(1-1/lev[g]+.004); sS=e*(1+1/lev[g]-.004); vv=v[j]*wt[g]
                if sL<ml and sL<p:
                    z=p/sL-1
                    if z<.01: D1+=vv
                    if z<.03: D3+=vv
                    if z<.06: D6+=vv
                if sS>mh and sS>p:
                    z=sS/p-1
                    if z<.01: U1+=vv
                    if z<.03: U3+=vv
                    if z<.06: U6+=vv
            tv+=v[j]; mh=max(mh,h[j]); ml=min(ml,l[j])
        tv+=1e-300; out[q,6]=6*(U1-D1)/tv; out[q,7]=4*(U3-D3)/tv; out[q,8]=3*(U6-D6)/tv; out[q,10]=4*(U3+D3)/tv
class Day:   # денні ряди з погодинних: лише завершені дні
    def __init__(s,P,h0):
        n=len(P); T=h0+np.arange(n); d_=T//24; s.d0=d_[0]; s.di=d_-s.d0; k=s.di[-1]+1; g=pd.DataFrame(P[:,:4]).groupby(s.di); s.H=g[1].max().reindex(range(k)).values; s.L=g[2].min().reindex(range(k)).values; s.C=g[3].last().reindex(range(k)).values
        q=pd.Series(s.C); f=lambda x:np.r_[np.nan,x.values[:-1]]; s.m200=f(q.rolling(200,min_periods=60).mean()); s.m50=f(q.rolling(50,min_periods=30).mean()); s.h365=f(pd.Series(s.H).rolling(365,min_periods=60).max()); s.l365=f(pd.Series(s.L).rolling(365,min_periods=60).min()); s.ph=f(pd.Series(s.H)); s.pl=f(pd.Series(s.L)); s.lag={k_:np.r_[np.full(k_,np.nan),s.C[:-k_]][:k] for k_ in(30,90,180)}
        r=np.diff(np.log(s.C),prepend=np.nan); s.v30=f(pd.Series(r).rolling(30,min_periods=20).std()); s.v365=f(pd.Series(r).rolling(365,min_periods=60).std())
def block2(P,bP,h0,rows,width,bday,sg):
    n=len(P); T,ut,day,hr,ld,ny=clock(n,h0); c=P[:,3]; h=P[:,1]; l=P[:,2]; o=P[:,0]; lc=np.log(c); D_=Day(P,h0); i=rows; w=D_.di; bw=bday.di; bc=bP[:,3]; f=lambda x:x[w]; g=lambda x:x[bw]; O=[];V=[]; sd=sg*np.sqrt(24)     # добова σ монети
    bs=np.maximum(g(bday.v30),.005); cs=np.maximum(f(D_.v30),.005); ln=np.log
    O+=[ln(bc/g(bday.m200))/(bs*10),ln(bc/g(bday.lag[30]))/(bs*5.5),ln(bc/g(bday.lag[90]))/(bs*9.5),ln(bc/g(bday.lag[180]))/(bs*13.4)]
    bh=np.maximum(g(bday.h365),bc); bl=np.minimum(g(bday.l365),bc); O.append(2*(ln(bc/bl)/ln(bh/bl)-.5)); O+=[ln(c/f(D_.m200))/(cs*10),ln(c/f(D_.lag[30]))/(cs*5.5),ln(c/f(D_.lag[90]))/(cs*9.5)]; ch=np.maximum(f(D_.h365),c); cl_=np.minimum(f(D_.l365),c); O.append(2*(ln(c/cl_)/ln(ch/cl_)-.5)); O.append(width)
    V+=[ln(g(bday.v30)/g(bday.v365)),np.sqrt(np.maximum(ln(bh/bc),0))*2,np.sqrt(np.maximum(ln(bc/bl),0))]
    # сесії поточної доби UTC: година j закрита; hr — година моменту відповіді
    hj=(ut-1)%24; dj=(ut-1)//24; st=np.arange(n)-hj; ld1=8-dst(dj,True).astype(int); ny1=14-dst(dj,False).astype(int); at=lambda k:np.where((k>=0)&(k<n),o[np.clip(k,0,n-1)],np.nan); sq=lambda k:np.sqrt(np.maximum(k,1)/24.)
    a_end=np.minimum(hj+1,ld1); O.append(ln(np.where(a_end>0,c[np.clip(st+a_end-1,0,n-1)],np.nan)/at(st))/(sd*sq(a_end)))
    k=np.clip(hj+1-ld1,0,None); O.append(np.where(hj>=ld1,ln(c[np.clip(st+np.minimum(hj,ny1-1),0,n-1)]/at(st+ld1))/(sd*sq(np.minimum(k,6))),0)); O.append(np.where(hj>=ny1,ln(c/at(st+ny1))/(sd*sq(hj+1-ny1)),0))
    ah=np.full(n,np.nan); al=ah.copy(); hd=pd.Series(np.where(hj<ld1,h,np.nan)); lw=pd.Series(np.where(hj<ld1,l,np.nan)); key=dj; ah=hd.groupby(key).cummax().groupby(key).ffill().values; al=lw.groupby(key).cummin().groupby(key).ffill().values
    ap=2*((c-al)/(ah-al+1e-300)-.5); O.append(np.clip(ap,-4,4)); O.append(np.where(hj>=ld1,((l<al)&(c>al)).astype(float)-((h>ah)&(c<ah)).astype(float),0))
    wk0=(dj+3)%7*24+hj; mo=np.array(dj,'datetime64[D]'); md=(mo-mo.astype('datetime64[M]').astype('datetime64[D]')).astype(int)*24+hj; ix=np.arange(n)
    O+=[ln(c/at(st))/(sd*sq(hj+1)),ln(c/at(ix-wk0))/(sd*sq(wk0+1)),ln(c/at(ix-md))/(sd*sq(md+1))]
    ph=f(D_.ph);pl=f(D_.pl); O.append(np.clip(2*((c-pl)/(ph-pl+1e-300)-.5),-4,4)); O.append(((l<pl)&(c>pl)).astype(float)-((h>ph)&(c<ph)).astype(float))
    hw=pd.Series(D_.H); wd=((np.arange(len(D_.C))+D_.d0+(1609459200//86400)+3)%7); wid=(np.arange(len(D_.C))-wd); gh=hw.groupby(wid).max(); gl=pd.Series(D_.L).groupby(wid).min(); pw=lambda q:q.reindex(wid-7).values[w]; O.append(np.clip(2*((c-pw(gl))/(pw(gh)-pw(gl)+1e-300)-.5),-4,4))
    S=np.stack([x[i] for x in O],1); atr=pd.Series(np.maximum(h-l,np.maximum(np.abs(h-np.r_[c[0],c[:-1]]),np.abs(l-np.r_[c[0],c[:-1]])))).ewm(alpha=1/14,adjust=False,ignore_na=True).mean().values
    E=np.full((len(i),12),np.nan); vv=np.nan_to_num(P[:,4]); levels(o,h,l,c,vv,atr,sg,i.astype(np.int64),E); S=np.c_[S,E[:,:9]]
    V+=[(hr<8).astype(float),((hr>=ld)&(hr<ld+8)).astype(float),((hr>=ny)&(hr<ny+7)).astype(float),((hr>=ny)&(hr<ld+8)).astype(float),(((ut//24)+3)%7>=5).astype(float),((hr-ld)%24)/12-1,((hr-ny)%24)/12-1,np.log((ah-al)/(c*sd)+.05)]
    U=np.stack([x[i] for x in V],1); U=np.c_[U,E[:,9:12]]; assert S.shape[1]==len(S2) and U.shape[1]==len(U2),(S.shape,U.shape); return np.nan_to_num(np.clip(S,-8,8)).astype('f2'),np.nan_to_num(np.clip(U,-8,8)).astype('f2')
def wid(data,h0):   # частка 20 монет вище власної 50-денної середньої
    a=[]
    for c in T20: q=Day(data[c]['P'],h0); a.append(np.where(np.isfinite(q.m50[q.di]),(data[c]['P'][:,3]>q.m50[q.di])*2.-1,np.nan))
    return np.nanmean(np.stack(a),0)
def sig(P): r=np.diff(np.log(P[:,3]),prepend=np.nan); return np.sqrt(pd.Series(r**2).ewm(span=400,min_periods=200).mean().values)
if __name__=='__main__':
    # MEXC: денна історія з архіву монети до появи на MEXC не потрібна — ряди з 2021
    Z=np.load('m20.npz'); c,h=Z['c'],Z['h']; X={k:mexc(k) for k in T20}; w=wid(X,0); bd=Day(X['BTC']['P'],0); S=np.zeros((len(c),len(S2)),'f2');U=np.zeros((len(c),len(U2)),'f2')
    for i,k in enumerate(T20): m=np.flatnonzero(c==i); P=X[k]['P']; S[m],U[m]=block2(P,X['BTC']['P'],0,h[m],w,bd,sig(P))
    np.savez('m20_2.npz',S=S,U=U); print('MEXC',S.shape,U.shape,'нулів',dict(zip(S2+U2,np.round((np.c_[S,U]==0).mean(0),2))),flush=True)
    use=json.load(open('use.json')); c=np.load('z_c.npy');h=np.load('z_h.npy'); X={k:arch(k+'USDT') for k in T20}; w=wid(X,-OFF); bd=Day(X['BTC']['P'],-OFF); bP=X['BTC']['P']; S=np.zeros((len(c),len(S2)),'f2');U=np.zeros((len(c),len(U2)),'f2')
    for i,k in enumerate(use): m=np.flatnonzero(c==i); P=(X.get(k[:-4]) or arch(k))['P']; S[m],U[m]=block2(P,bP,-OFF,h[m]+OFF,w,bd,sig(P))
    np.save('z_S2.npy',S);np.save('z_U2.npy',U); print('архів',S.shape,np.abs(np.c_[S,U].astype('f4')).max(0).round(1),flush=True)
