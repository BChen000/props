// Soft-sphere marbles against boxes, capsules, spheres, bowls, discs and height fields, some of them moving.
// sim job.bin out_pos.f32 out_quat.i16 out_ev.f32
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
typedef double D;
typedef struct { int type, mat, mov, pad; D p[16]; D mu, e, roll, pad2; } Prim;   // see simlib.py for the layouts
typedef struct { D t0, x[3], v[3], r, tdie, zdie, w[3], pad; } Mb;
typedef struct { int M, P, NM, F, sub, hx, hy, nth; D g[3], fps, k, visc, wdamp, vdamp, hf[6], box[6], evmin, mbmu, mbe; } Hd;
static Hd H; static Prim* P; static Mb* mb; static float *mv, *hfz;   // movers: F*NM*13 (pos3, rot9 row-major, spin)
static D *X, *V, *W, *Q, *FO, *TO; static char* on; static float* lastev;
static int *cst, *cit; static int cn[3]; static D cc, lo[3];
static int *hd2, *nx2;
static inline D dot(const D*a, const D*b){ return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
static void rotq(D* q, const D* w, D dt){ D a=w[0]*dt*.5,b=w[1]*dt*.5,c=w[2]*dt*.5; D x=q[0],y=q[1],z=q[2],s=q[3];
  q[0]=x+(a*s+b*z-c*y); q[1]=y+(b*s+c*x-a*z); q[2]=z+(c*s+a*y-b*x); q[3]=s-(a*x+b*y+c*z); D n=1/sqrt(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]); for(int i=0;i<4;i++) q[i]*=n; }
// signed distance and outward normal of prim in its own frame; returns 0 if far
static int sdf(const Prim* pr, const D* q, D r, D* n, D* d){
  const D* p=pr->p; switch(pr->type){
  case 0: { D a[3],m=0; int in=1; for(int i=0;i<3;i++){ a[i]=q[i]<-p[i]?-p[i]:q[i]>p[i]?p[i]:q[i]; if(a[i]!=q[i]) in=0; }     // box half sizes
    if(!in){ D e[3]={q[0]-a[0],q[1]-a[1],q[2]-a[2]}; m=sqrt(dot(e,e)); if(m>r) return 0; for(int i=0;i<3;i++) n[i]=e[i]/m; *d=m; return 1; }
    int b=0; D bd=1e9; for(int i=0;i<3;i++){ D t=p[i]-fabs(q[i]); if(t<bd){bd=t;b=i;} } n[0]=n[1]=n[2]=0; n[b]=q[b]>0?1:-1; *d=-bd; return 1; }
  case 1: { D h=p[0],R=p[1]; D z=q[2]<-h?-h:q[2]>h?h:q[2]; D e[3]={q[0],q[1],q[2]-z}; D m=sqrt(dot(e,e)); if(m>r+R||m<1e-9) return 0; for(int i=0;i<3;i++) n[i]=e[i]/m; *d=m-R; return 1; } // capsule half length, radius
  case 2: { D m=sqrt(dot(q,q)); if(m>p[0]+r||m<1e-9) return 0; for(int i=0;i<3;i++) n[i]=q[i]/m; *d=m-p[0]; return 1; }        // ball
  case 3: { D m=sqrt(dot(q,q)); if(m<p[0]-r||m<1e-9) return 0; if(q[2]>p[1]) { D w=sqrt(q[0]*q[0]+q[1]*q[1]); if(w<p[2]-r) return 0; } for(int i=0;i<3;i++) n[i]=-q[i]/m; *d=p[0]-m; if(*d<-2*r) return 0; return 1; } // inside of a ball, open above z=p1 within p2
  case 4: { D R=p[0],h=p[1]; D w=sqrt(q[0]*q[0]+q[1]*q[1]); D dr=w-R,dz=fabs(q[2])-h; if(dr>r||dz>r) return 0; D s=q[2]>0?1:-1;        // solid cylinder radius, half height
    if(dr<=0&&dz<=0){ if(dz>dr){ n[0]=n[1]=0;n[2]=s;*d=dz; } else { n[0]=q[0]/w;n[1]=q[1]/w;n[2]=0;*d=dr; } return 1; }
    D er=dr>0?dr:0,ez=dz>0?dz:0,m=sqrt(er*er+ez*ez); if(m>r) return 0; n[0]=er*q[0]/(w*m+1e-12);n[1]=er*q[1]/(w*m+1e-12);n[2]=s*ez/m;*d=m; return 1; }
  case 5: { D R=p[0],h=p[1]; D w=sqrt(q[0]*q[0]+q[1]*q[1]); if(fabs(q[2])>h||w<1e-9) return 0; D d0=R-w; if(d0>r||d0<-3*r) return 0; n[0]=-q[0]/w;n[1]=-q[1]/w;n[2]=0;*d=d0; return 1; } // inside of a tube
  case 6: { D w=sqrt(q[0]*q[0]+q[1]*q[1]); D c=p[1],s=p[0]; D a=w*c+ (q[2]-p[2])*s; D ax=-q[2]+p[2]; if(ax<-r||q[2]<-r) return 0; if(a>r) return 0; if(a<-4*r) return 0; D iw=w>1e-9?1/w:0; n[0]=c*q[0]*iw;n[1]=c*q[1]*iw;n[2]=s;*d=a; return 1; } // solid cone: sin,cos of slope normal, height
  } return 0; }
static inline void hit(int i, const D* n, D d, D r, const D* vs, D mu, D e, D roll, D* f, D* tq, D* vnout){
  D* v=V+3*i; D* w=W+3*i; D pen=r-d; if(pen<=0) return; D rc[3]={-n[0]*r,-n[1]*r,-n[2]*r};
  D vc[3]={v[0]+w[1]*rc[2]-w[2]*rc[1]-vs[0],v[1]+w[2]*rc[0]-w[0]*rc[2]-vs[1],v[2]+w[0]*rc[1]-w[1]*rc[0]-vs[2]};
  D vn=dot(vc,n); D m=1; D k=H.k; D c=2*sqrt(k*m)*(-log(e)/sqrt(M_PI*M_PI+log(e)*log(e))); D fn=k*pen-c*vn; if(fn<0) fn=0; if(pen>.10*r&&vn>.6) fn=0;
  D vt[3]={vc[0]-vn*n[0],vc[1]-vn*n[1],vc[2]-vn*n[2]}; D s=sqrt(dot(vt,vt)); D ft=mu*fn, fv=H.visc*s; if(ft>fv) ft=fv; D q=s>1e-9?-ft/s:0; D F[3]; for(int a=0;a<3;a++){ F[a]=fn*n[a]+q*vt[a]; f[a]+=F[a]; }
  D T[3]={q*(rc[1]*vt[2]-rc[2]*vt[1]),q*(rc[2]*vt[0]-rc[0]*vt[2]),q*(rc[0]*vt[1]-rc[1]*vt[0])}; for(int a=0;a<3;a++) tq[a]+=T[a]-roll*fn*r*w[a]*0.02; if(-vn>*vnout) *vnout=-vn; }
typedef struct { int n, M, nt, NP; float y0, dy, band, kp, amax, tnh, ystop, pad; } Gd; static Gd GD; static float *gcx,*ghw,*gvt,*gf; static double yref;
static void guide(int i, D t, const D* x, D* F){
  D q=(x[1]-GD.y0)/GD.dy; int k=(int)floor(q); if(k<1) k=1; if(k>GD.n-3) k=GD.n-3; D a=q-k; if(a<0)a=0; if(a>1)a=1; D cx=gcx[k]*(1-a)+gcx[k+1]*a, s=(gcx[k+1]-gcx[k-1])/(2*GD.dy), hw=ghw[k]*(1-a)+ghw[k+1]*a, vt=gvt[k]*(1-a)+gvt[k+1]*a; D l=1/sqrt(1+s*s); D T[2]={s*l,l},N[2]={l,-s*l}; D u=(x[0]-cx)*l; D* v=V+3*i;
  D ft=t*GD.tnh; int j=(int)ft; if(j>GD.nt-2) j=GD.nt-2; D b=ft-j; D f=gf[(size_t)i*GD.nt+j]*(1-b)+gf[(size_t)i*GD.nt+j+1]*b; D e=yref-x[1]; if(e>20)e=20; if(e<-20)e=-20; D tg=vt*f*(1+GD.band*e); if(f<=0.001) return;
  D vT=v[0]*T[0]+v[1]*T[1], vN=v[0]*N[0]+v[1]*N[1]; D c=GD.kp*(tg-vT); if(c>GD.amax)c=GD.amax; if(c<-GD.amax)c=-GD.amax; F[0]+=c*T[0]; F[1]+=c*T[1];
  D o=fabs(u)-hw; D z=0; if(o>0){ z=-(u>0?1:-1)*(22*o)-3.0*vN; } else z=-.35*vN; F[0]+=z*N[0]; F[1]+=z*N[1]; }
int main(int c, char** v){
  FILE* f=fopen(v[1],"rb"); if(fread(&H,sizeof H,1,f)!=1) return 1; P=malloc(sizeof(Prim)*(H.P+1)); mb=malloc(sizeof(Mb)*(H.M+1)); if(fread(P,sizeof(Prim),H.P,f)!=(size_t)H.P) return 2; if(fread(mb,sizeof(Mb),H.M,f)!=(size_t)H.M) return 3;
  size_t nm=(size_t)(H.F+1)*H.NM*13; mv=malloc(4*nm+4); if(fread(mv,4,nm,f)!=nm) return 4; size_t nh=(size_t)H.hx*H.hy; hfz=malloc(4*nh+4); if(fread(hfz,4,nh,f)!=nh) return 5; fclose(f);
  { FILE* g=fopen(v[5],"rb"); if(!g||fread(&GD,sizeof GD,1,g)!=1) return 6; gcx=malloc(4*GD.n); ghw=malloc(4*GD.n); gvt=malloc(4*GD.n); gf=malloc(4*(size_t)GD.M*GD.nt); if(fread(gcx,4,GD.n,g)!=(size_t)GD.n||fread(ghw,4,GD.n,g)!=(size_t)GD.n||fread(gvt,4,GD.n,g)!=(size_t)GD.n||fread(gf,4,(size_t)GD.M*GD.nt,g)!=(size_t)GD.M*GD.nt) return 7; fclose(g); }
  int M=H.M; X=calloc(3*M,8);V=calloc(3*M,8);W=calloc(3*M,8);Q=calloc(4*M,8);FO=calloc(3*M,8);TO=calloc(3*M,8);on=calloc(M,1);lastev=calloc(M,4); D rm=0; for(int i=0;i<M;i++){ if(mb[i].r>rm) rm=mb[i].r; Q[4*i+3]=1; }
  // static prims into a grid
  cc=fmax(rm*3,0.05); D ext[3]; for(int a=0;a<3;a++){ lo[a]=H.box[a]; ext[a]=H.box[a+3]-lo[a]; } while(ext[0]*ext[1]*ext[2]/(cc*cc*cc)>8e6) cc*=1.3; for(int a=0;a<3;a++) cn[a]=(int)(ext[a]/cc)+1; size_t nc=(size_t)cn[0]*cn[1]*cn[2]; cst=calloc(nc+1,4);
  for(int pass=0;pass<2;pass++){ int* cur=NULL; if(pass){ for(size_t i=0;i<nc;i++) cst[i+1]+=cst[i]; cit=malloc(4*(size_t)cst[nc]+4); cur=malloc(4*nc); memcpy(cur,cst,4*nc); }
    for(int j=0;j<H.P;j++){ if(P[j].mov>=0) continue; const D* p=P[j].p; D e[3]; const D* R=p+7; D q[3]={0,0,0}; int ty=P[j].type; if(ty==0){q[0]=p[0];q[1]=p[1];q[2]=p[2];} else if(ty==1){q[0]=q[1]=p[1];q[2]=p[0]+p[1];} else if(ty==2||ty==3){q[0]=q[1]=q[2]=p[0];} else if(ty==4||ty==5){q[0]=q[1]=p[0];q[2]=p[1];} else {q[0]=q[1]=p[2]*p[0]/p[1]+.01;q[2]=p[2];}
      for(int a=0;a<3;a++) e[a]=fabs(R[3*a])*q[0]+fabs(R[3*a+1])*q[1]+fabs(R[3*a+2])*q[2]+rm*1.05+ (ty==3||ty==5?3*rm:0); int a0[3],a1[3]; for(int a=0;a<3;a++){ a0[a]=(int)floor((p[4+a]-e[a]-lo[a])/cc); a1[a]=(int)floor((p[4+a]+e[a]-lo[a])/cc); if(a0[a]<0)a0[a]=0; if(a1[a]>=cn[a])a1[a]=cn[a]-1; }
      for(int z=a0[2];z<=a1[2];z++)for(int y=a0[1];y<=a1[1];y++)for(int x=a0[0];x<=a1[0];x++){ size_t k=((size_t)z*cn[1]+y)*cn[0]+x; if(pass) cit[cur[k]++]=j; else cst[k+1]++; } } if(cur) free(cur); }
  int HS=1<<16; hd2=malloc(4*HS); nx2=malloc(4*(M+1)); D gc=2.02*rm; FILE *fp=fopen(v[2],"wb"),*fq=fopen(v[3],"wb"),*fe=fopen(v[4],"wb"); float* ob=malloc(12*(size_t)M+4); short* oq=malloc(8*(size_t)M+8); D dt=1.0/(H.fps*H.sub); omp_set_num_threads(getenv("SIMTH")?atoi(getenv("SIMTH")):1);
  #define HASH(a,b,c) ((((unsigned)(a)*73856093u)^((unsigned)(b)*19349663u)^((unsigned)(c)*83492791u))&(HS-1))
  float* evb=malloc(4*7*200000); int nev;
  for(int fr=0;fr<=H.F;fr++){
    for(int i=0;i<M;i++){ if(on[i]==1){ for(int a=0;a<3;a++) ob[3*i+a]=X[3*i+a]; } else ob[3*i]=ob[3*i+1]=ob[3*i+2]=NAN; for(int a=0;a<4;a++) oq[4*i+a]=(short)lrint(Q[4*i+a]*32767); }
    { double a=0; int k=0; for(int i=0;i<M;i++) if(on[i]==1){ a+=X[3*i+1]; k++; } yref=k?a/k:0; } if(fr<H.F){ fwrite(ob,4,3*M,fp); fwrite(oq,2,4*M,fq); } if(fr==H.F) break; nev=0;
    for(int s=0;s<H.sub;s++){ D t=(fr+(D)s/H.sub)/H.fps; D u=(D)s/H.sub; const float* m0=mv+(size_t)fr*H.NM*13; const float* m1=m0+H.NM*13;
      for(int i=0;i<M;i++){ if(!on[i]&&t>=mb[i].t0){ on[i]=1; for(int a=0;a<3;a++){X[3*i+a]=mb[i].x[a];V[3*i+a]=mb[i].v[a];W[3*i+a]=mb[i].w[a];} } else if(on[i]==1&&(t>=mb[i].tdie||X[3*i+2]<mb[i].zdie)) on[i]=2; }
      memset(hd2,-1,4*HS); for(int i=0;i<M;i++) if(on[i]==1){ unsigned h=HASH((int)floor(X[3*i]/gc),(int)floor(X[3*i+1]/gc),(int)floor(X[3*i+2]/gc)); nx2[i]=hd2[h]; hd2[h]=i; }
      #pragma omp parallel for schedule(dynamic,64)
      for(int i=0;i<M;i++) if(on[i]==1){ D* x=X+3*i; D F[3]={0,0,0},T[3]={0,0,0}; D r=mb[i].r; D vm=0,vb=0; int mt=-1; D z0[3]={0,0,0};
        int cx=(int)floor(x[0]/gc),cy=(int)floor(x[1]/gc),cz=(int)floor(x[2]/gc); int seen[27],ns=0;
        for(int dz=-1;dz<=1;dz++)for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){ unsigned h=HASH(cx+dx,cy+dy,cz+dz); int dup=0; for(int q=0;q<ns;q++) if(seen[q]==(int)h){dup=1;break;} if(dup) continue; seen[ns++]=h;
          for(int j=hd2[h];j>=0;j=nx2[j]){ if(j==i) continue; D e[3]={x[0]-X[3*j],x[1]-X[3*j+1],x[2]-X[3*j+2]}; D R=r+mb[j].r; D d2=dot(e,e); if(d2>=R*R||d2<1e-14) continue; D d=sqrt(d2); D n[3]={e[0]/d,e[1]/d,e[2]/d}; D rj=mb[j].r; D* wj=W+3*j; D rr[3]={n[0]*rj,n[1]*rj,n[2]*rj};
            D vs[3]={V[3*j]+wj[1]*rr[2]-wj[2]*rr[1],V[3*j+1]+wj[2]*rr[0]-wj[0]*rr[2],V[3*j+2]+wj[0]*rr[1]-wj[1]*rr[0]}; D q=0; D f2[3]={0,0,0},t2[3]={0,0,0}; hit(i,n,d-rj,r,vs,H.mbmu,H.mbe,0,f2,t2,&q); for(int a=0;a<3;a++){F[a]+=.5*f2[a];T[a]+=.5*t2[a];} if(q>vb) vb=q; } }
        int k0=(int)floor((x[0]-lo[0])/cc),k1=(int)floor((x[1]-lo[1])/cc),k2=(int)floor((x[2]-lo[2])/cc);
        if(k0>=0&&k1>=0&&k2>=0&&k0<cn[0]&&k1<cn[1]&&k2<cn[2]){ size_t k=((size_t)k2*cn[1]+k1)*cn[0]+k0; for(int q=cst[k];q<cst[k+1];q++){ const Prim* pr=P+cit[q]; const D* p=pr->p; const D* R=p+7; D e[3]={x[0]-p[4],x[1]-p[5],x[2]-p[6]}; D l[3]={R[0]*e[0]+R[3]*e[1]+R[6]*e[2],R[1]*e[0]+R[4]*e[1]+R[7]*e[2],R[2]*e[0]+R[5]*e[1]+R[8]*e[2]}; D n[3],d;
            if(sdf(pr,l,r,n,&d)){ D nn[3]={R[0]*n[0]+R[1]*n[1]+R[2]*n[2],R[3]*n[0]+R[4]*n[1]+R[5]*n[2],R[6]*n[0]+R[7]*n[1]+R[8]*n[2]}; D b=vm; hit(i,nn,d,r,z0,pr->mu,pr->e,pr->roll,F,T,&vm); if(vm>b) mt=pr->mat; } } }
        for(int j=0;j<H.P;j++) if(P[j].mov>=0){ const Prim* pr=P+j; const float *a0=m0+13*pr->mov,*a1=m1+13*pr->mov; D p[3],R[9]; if(a0[0]<-9e5) continue; for(int a=0;a<3;a++) p[a]=a0[a]+(a1[a]-a0[a])*u; for(int a=0;a<9;a++) R[a]=a0[3+a]+(a1[3+a]-a0[3+a])*u; const D* o=pr->p+4; const D* Ro=pr->p+7;
            D e[3]={x[0]-p[0],x[1]-p[1],x[2]-p[2]}; D bl[3]={R[0]*e[0]+R[3]*e[1]+R[6]*e[2]-o[0],R[1]*e[0]+R[4]*e[1]+R[7]*e[2]-o[1],R[2]*e[0]+R[5]*e[1]+R[8]*e[2]-o[2]}; D l[3]={Ro[0]*bl[0]+Ro[3]*bl[1]+Ro[6]*bl[2],Ro[1]*bl[0]+Ro[4]*bl[1]+Ro[7]*bl[2],Ro[2]*bl[0]+Ro[5]*bl[1]+Ro[8]*bl[2]}; D n[3],d;
            if(sdf(pr,l,r,n,&d)){ D n1[3]={Ro[0]*n[0]+Ro[1]*n[1]+Ro[2]*n[2],Ro[3]*n[0]+Ro[4]*n[1]+Ro[5]*n[2],Ro[6]*n[0]+Ro[7]*n[1]+Ro[8]*n[2]}; D nn[3]={R[0]*n1[0]+R[1]*n1[1]+R[2]*n1[2],R[3]*n1[0]+R[4]*n1[1]+R[5]*n1[2],R[6]*n1[0]+R[7]*n1[1]+R[8]*n1[2]};
              D cp[3]={bl[0]+o[0],bl[1]+o[1],bl[2]+o[2]}; D vs[3]; for(int a=0;a<3;a++){ D q0=a0[a]+a0[3+3*a]*cp[0]+a0[4+3*a]*cp[1]+a0[5+3*a]*cp[2],q1=a1[a]+a1[3+3*a]*cp[0]+a1[4+3*a]*cp[1]+a1[5+3*a]*cp[2]; vs[a]=(q1-q0)*H.fps; } D sp=a0[12]+(a1[12]-a0[12])*u; vs[0]+=-sp*e[1]; vs[1]+=sp*e[0]; D b=vm; hit(i,nn,d,r,vs,pr->mu,pr->e,pr->roll,F,T,&vm); if(vm>b) mt=pr->mat; } }
        if(H.hx>1){ D gx=(x[0]-H.hf[0])/H.hf[2],gy=(x[1]-H.hf[1])/H.hf[2]; int ix=(int)floor(gx),iy=(int)floor(gy); if(ix>=0&&iy>=0&&ix<H.hx-1&&iy<H.hy-1){ D a=gx-ix,b=gy-iy; const float* z=hfz+(size_t)iy*H.hx+ix; D z00=z[0],z10=z[1],z01=z[H.hx],z11=z[H.hx+1]; D h=z00*(1-a)*(1-b)+z10*a*(1-b)+z01*(1-a)*b+z11*a*b; D dx=((z10-z00)*(1-b)+(z11-z01)*b)/H.hf[2],dy=((z01-z00)*(1-a)+(z11-z10)*a)/H.hf[2]; D l=1/sqrt(1+dx*dx+dy*dy); D d=(x[2]-h)*l; if(d<r&&d>-6*r){ D n[3]={-dx*l,-dy*l,l}; D bb=vm; hit(i,n,d,r,z0,H.hf[3],H.hf[4],H.hf[5],F,T,&vm); if(vm>bb) mt=9; } } }
        if(vb>vm&&vb>H.evmin){ vm=vb; mt=7; }
        guide(i,t,x,F);
        for(int a=0;a<3;a++){ FO[3*i+a]=F[a]; TO[3*i+a]=T[a]; }
        if(vm>H.evmin&&mt>=0&&t-lastev[i]>0.045){ lastev[i]=t; int q; 
          #pragma omp atomic capture
          q=nev++;
          if(q<200000){ float* o=evb+7*q; o[0]=t;o[1]=i;o[2]=vm;o[3]=mt;o[4]=x[0];o[5]=x[1];o[6]=x[2]; } } }
      #pragma omp parallel for schedule(static)
      for(int i=0;i<M;i++) if(on[i]==1){ D r=mb[i].r; for(int a=0;a<3;a++){ V[3*i+a]+=dt*(FO[3*i+a]+H.g[a]-H.vdamp*V[3*i+a]); W[3*i+a]+=dt*(TO[3*i+a]/(0.4*r*r)-H.wdamp*W[3*i+a]); X[3*i+a]+=dt*V[3*i+a]; } D s2=dot(V+3*i,V+3*i); if(s2>900){ D q=30/sqrt(s2); for(int a=0;a<3;a++) V[3*i+a]*=q; } if(s%4==0) rotq(Q+4*i,W+3*i,dt*4); } }
    fwrite(evb,28,nev<200000?nev:200000,fe); }
  fclose(fp);fclose(fq);fclose(fe); return 0; }
