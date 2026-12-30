// stdin: рядки orderbook.*; argv: tick, файл угод (csv без заголовка: ts,side(1/-1),size,price), вихід
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define NT (1<<23)
#define F 44
static double *q[2]; static int *born[2]; static float *mx[2]; static double *ex[2]; static int *exs[2];
static int best[2]; static double tick; 
static inline double num(char**p){char*s=*p;double v=0,f=0,d=1;int neg=0;if(*s=='-'){neg=1;s++;}while(*s>='0'&&*s<='9')v=v*10+*s++-'0';if(*s=='.'){s++;while(*s>='0'&&*s<='9'){d*=10;f=f*10+*s++-'0';}v+=f/d;}*p=s;return neg?-v:v;}
static int cmp(const void*a,const void*b){double x=*(double*)a,y=*(double*)b;return x<y?-1:x>y;}
static int used[2][4000000],nu[2];
int main(int c,char**a){ tick=atof(a[1]); FILE*tf=fopen(a[2],"r"),*of=fopen(a[3],"wb"); for(int s=0;s<2;s++){q[s]=calloc(NT,8);born[s]=calloc(NT,4);mx[s]=calloc(NT,4);ex[s]=calloc(NT,8);exs[s]=calloc(NT,4);}
 double tt=0,tz=0,tp=0;int ts_=0;int have=tf&&fscanf(tf,"%lf,%d,%lf,%lf",&tt,&ts_,&tz,&tp)==4;
 size_t cap=1<<24;char*L=malloc(cap);ssize_t n;long cur=-1;float R[F];double mnB=1e300,mxB=0,mnA=1e300,mxA=0,buy=0,sell=0;double big[2]={0,0};long day0=-1;best[0]=-1;best[1]=-1;
 while((n=getline(&L,&cap,stdin))>0){ char*p=strstr(L,"\"ts\":"); if(!p)continue; p+=5; double ts=num(&p); long sec=(long)(ts/1000); if(day0<0){day0=sec/86400*86400; if(sec%86400>86000)day0+=86400;}
  while(have&&tt*1000<=ts){ int ix=(int)llround(tp/tick); double u=tz*tp; if(ts_>0)buy+=u;else sell+=u; int s=ts_>0?1:0; if(u>big[s])big[s]=u; if(ix>0&&ix<NT){ int now=(int)(tt-day0)+100000; if(now-exs[s][ix]>120)ex[s][ix]=0; ex[s][ix]+=u; exs[s][ix]=now;} have=fscanf(tf,"%lf,%d,%lf,%lf",&tt,&ts_,&tz,&tp)==4; }
  int snap=strstr(L,"\"type\":\"snapshot\"")!=0; if(snap)for(int s=0;s<2;s++){for(int i=0;i<nu[s];i++)q[s][used[s][i]]=0;nu[s]=0;best[s]=-1;}
  for(int s=0;s<2;s++){ char*z=strstr(L,s?"\"a\":[":"\"b\":["); if(!z)continue; z+=5; while(*z=='['||*z==','){ if(*z==',')z++; if(*z!='[')break; z+=2; double pr=num(&z); z+=3; double sz=num(&z); z+=2; int ix=(int)llround(pr/tick); if(ix<=0||ix>=NT)continue; if(q[s][ix]==0&&nu[s]<4000000&&sz>0)used[s][nu[s]++]=ix; q[s][ix]=sz; if(sz>0){ if(best[s]<0||(s==0?ix>best[s]:ix<best[s]))best[s]=ix; } } }
  for(int s=0;s<2;s++){ int k=0; if(best[s]>0)while(q[s][best[s]]<=0&&k<20000){best[s]+=s?1:-1;k++; if(best[s]<=0||best[s]>=NT-1)break;} }
  if(best[0]<=0||best[1]<=0||best[0]>=best[1])continue; double B=best[0]*tick,A=best[1]*tick;
  if(cur<0)cur=sec;
  if(sec!=cur){ memset(R,0,sizeof R); R[0]=(float)(cur-day0); R[1]=mnB;R[2]=mxB;R[3]=mnA;R[4]=mxA;R[5]=B;R[6]=A;R[7]=buy;R[8]=sell; R[9]=big[0];R[10]=big[1]; double mid=(A+B)/2; static double v[8000];
   for(int s=0;s<2;s++){ int m=0; double D[4]={0};int st=(int)(mid*.02/tick);if(st>7000)st=7000; int far=0; for(int k=0;k<st;k++){int ix=best[s]+(s?k:-k); if(ix<=0||ix>=NT)break; double u=q[s][ix]*ix*tick; if(u>0){ double d=fabs(ix*tick/mid-1); if(m<8000)v[m++]=u; far=k; if(d<=.001)D[0]+=u; if(d<=.0025)D[1]+=u; if(d<=.005)D[2]+=u; if(d<=.01)D[3]+=u;} }
    for(int j=0;j<4;j++)R[11+s*4+j]=D[j]; if(m<10)continue; qsort(v,m,8,cmp); double md=v[m/2]; R[19+s]=md; R[21+s]=(float)(far*tick/mid);
    double w1=0,w2=0,w3=0;int i1=0,i2=0,i3=0; int now=(int)(cur-day0)+100000; for(int k=0;k<=far;k++){int ix=best[s]+(s?k:-k); double u=q[s][ix]*ix*tick; if(u>=5*md){ if(!born[s][ix]){born[s][ix]=now;mx[s][ix]=0;} if(u>mx[s][ix])mx[s][ix]=u; if(u>w1){w3=w2;i3=i2;w2=w1;i2=i1;w1=u;i1=ix;}else if(u>w2){w3=w2;i3=i2;w2=u;i2=ix;}else if(u>w3){w3=u;i3=ix;} } else if(u<2.5*md)born[s][ix]=0; }
    int I[3]={i1,i2,i3};double W[3]={w1,w2,w3}; for(int j=0;j<3;j++)if(I[j]){R[23+s*9+j*3]=I[j]*tick;R[24+s*9+j*3]=W[j];R[25+s*9+j*3]=now-born[s][I[j]];}
    int bx=best[s]; int e=s?1:0; R[41+s]=(now-exs[e][bx]<=60)?ex[e][bx]:0; }
   R[43]=q[0][best[0]]*B; fwrite(R,4,F,of);
   cur=sec;mnB=mnA=1e300;mxB=mxA=0;buy=sell=0;big[0]=big[1]=0; }
  if(B<mnB)mnB=B;if(B>mxB)mxB=B;if(A<mnA)mnA=A;if(A>mxA)mxA=A; }
 fclose(of);return 0;}
