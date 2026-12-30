#define _GNU_SOURCE
/* Test shim: stands in for libmali + KMS so the firmware's RetroArch can run under qemu with Mesa llvmpipe. */
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
typedef void*P; typedef unsigned U; typedef int I;
static P he,hg; static P E(const char*n){if(!he)he=dlopen("libEGL.so.1",RTLD_NOW);return dlsym(he,n);} 
static P G(const char*n){if(!hg)hg=dlopen("libGLESv2.so.2",RTLD_NOW);return dlsym(hg,n);} 
#define W 1280
#define H 720
static unsigned long c_draw,c_vtx,c_sub,c_subpx,c_tex,c_texpx,c_prog,c_swap,c_buf,c_bufb,c_clear,c_uni; static double c_area; static int vw=W,vh=H;
typedef struct{uint32_t c;uint16_t hd,hs,he,ht,hk,vd,vs,ve,vt,vc;uint32_t vr,fl,ty;char n[32];}Mode;
typedef struct{I nf;uint32_t*f;I nc;uint32_t*c;I nn;uint32_t*n;I ne;uint32_t*e;uint32_t a,b,cc,d;}Res;
typedef struct{uint32_t id,enc,ty,tid;U conn;uint32_t mw,mh;U sp;I nm;Mode*m;I np;uint32_t*p;uint64_t*pv;I ne;uint32_t*e;}Conn;
typedef struct{uint32_t id,ty,crtc,pc,pcl;}Enc;
typedef struct{uint32_t id,buf,x,y,w,h;I mv;Mode m;I g;}Crtc;
typedef struct{uint32_t id,w,h,pitch,bpp,depth,handle;}FB;
static uint32_t one=1; static Mode mode={74250,W,1390,1430,1650,0,H,725,730,750,0,60,0,0x48,"1280x720"};
Res*drmModeGetResources(I fd){Res*r=calloc(1,sizeof*r);r->nc=r->nn=r->ne=1;r->c=r->n=r->e=&one;r->b=r->d=4096;return r;}
void drmModeFreeResources(P p){free(p);} 
Conn*drmModeGetConnector(I fd,uint32_t i){Conn*c=calloc(1,sizeof*c);c->id=1;c->enc=1;c->ty=11;c->conn=1;c->nm=1;c->m=&mode;c->ne=1;c->e=&one;return c;}
void drmModeFreeConnector(P p){free(p);} 
Enc*drmModeGetEncoder(I fd,uint32_t i){Enc*e=calloc(1,sizeof*e);e->id=1;e->crtc=1;e->pc=1;return e;}
void drmModeFreeEncoder(P p){free(p);} 
Crtc*drmModeGetCrtc(I fd,uint32_t i){Crtc*c=calloc(1,sizeof*c);c->id=1;c->w=W;c->h=H;c->mv=1;c->m=mode;return c;}
void drmModeFreeCrtc(P p){free(p);} 
FB*drmModeGetFB(I fd,uint32_t i){FB*f=calloc(1,sizeof*f);f->w=W;f->h=H;f->bpp=32;f->depth=24;f->pitch=W*4;return f;}
void drmModeFreeFB(P p){free(p);} 
I drmModeAddFB(I a,uint32_t w,uint32_t h,uint8_t d,uint8_t b,uint32_t p,uint32_t bo,uint32_t*id){*id=1;return 0;}
I drmModeRmFB(I f,uint32_t i){return 0;} I drmSetMaster(I f){return 0;} I drmDropMaster(I f){return 0;}
I drmModeSetCrtc(I f,uint32_t c,uint32_t b,uint32_t x,uint32_t y,uint32_t*cn,I n,Mode*m){return 0;}
static P flipud; static int vs=-1;
I drmModePageFlip(I fd,uint32_t c,uint32_t fb,uint32_t fl,P u){flipud=u;return 0;}
typedef struct{I ver;void(*vb)(I,U,U,U,P);void(*pf)(I,U,U,U,P);}Ev;
I drmHandleEvent(I fd,Ev*e){ if(vs<0)vs=getenv("FM_VSYNC")!=0; if(vs){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);long r=16666667-t.tv_nsec%16666667;struct timespec s={0,r};nanosleep(&s,0);} if(e->pf)e->pf(fd,0,0,0,flipud);return 0;}
/* gbm */
static P ud; static char dev_,surf_,bo_;
typedef union{P p;uint32_t u;uint64_t l;}HU;
P gbm_create_device(I fd){return &dev_;} void gbm_device_destroy(P p){} P gbm_surface_create(P d,uint32_t w,uint32_t h,uint32_t f,uint32_t g){return &surf_;} void gbm_surface_destroy(P p){}
I gbm_surface_has_free_buffers(P p){return 1;} P gbm_surface_lock_front_buffer(P p){return &bo_;} void gbm_surface_release_buffer(P p,P b){}
HU gbm_bo_get_handle(P b){HU h;h.l=1;return h;} uint32_t gbm_bo_get_width(P b){return W;} uint32_t gbm_bo_get_height(P b){return H;} uint32_t gbm_bo_get_stride(P b){return W*4;} P gbm_bo_get_user_data(P b){return ud;} void gbm_bo_set_user_data(P b,P d,P f){ud=d;}
/* egl */
#define FW(r,n,a,b) r n a{static r(*f)a;if(!f)f=E(#n);return f b;}
P eglGetDisplay(P d){P(*f)(U,P,const I*)=E("eglGetPlatformDisplay");return f(0x31DD,0,0);} 
FW(U,eglInitialize,(P d,I*a,I*b),(d,a,b)) FW(U,eglTerminate,(P d),(d)) FW(U,eglBindAPI,(U a),(a)) FW(I,eglGetError,(void),())
FW(const char*,eglQueryString,(P d,I n),(d,n))
FW(U,eglDestroyContext,(P d,P c),(d,c)) FW(U,eglDestroySurface,(P d,P s),(d,s)) FW(U,eglMakeCurrent,(P d,P a,P b,P c),(d,a,b,c)) FW(P,eglGetCurrentContext,(void),())
FW(P,eglCreateContext,(P d,P c,P s,const I*a),(d,c,s,a)) FW(U,eglQuerySurface,(P d,P s,I a,I*v),(d,s,a,v)) FW(U,eglGetConfigs,(P d,P*c,I n,I*o),(d,c,n,o))
U eglGetConfigAttrib(P d,P c,I a,I*v){U(*f)(P,P,I,I*)=E("eglGetConfigAttrib");U r=f(d,c,a,v);if(a==0x302E)*v=0x34325258;return r;}
U eglChooseConfig(P d,const I*a,P*c,I n,I*o){U(*f)(P,const I*,P*,I,I*)=E("eglChooseConfig");I b[64];int i=0;for(;a&&a[i]!=0x3038&&i<60;i+=2){b[i]=a[i];b[i+1]=a[i]==0x3033?1:a[i+1];}b[i]=0x3038;return f(d,b,c,n,o);} 
P eglCreateWindowSurface(P d,P c,P w,const I*a){P(*f)(P,P,const I*)=E("eglCreatePbufferSurface");I at[]={0x3057,W,0x3056,H,0x3038};return f(d,c,at);} 
U eglSwapInterval(P d,I i){fprintf(stderr,"FM swapinterval %d\n",i);return 1;}
static void dump(const char*n){static unsigned char*b;if(!b)b=malloc(W*H*4);void(*bf)(U,U)=G("glBindFramebuffer");void(*rp)(I,I,I,I,U,U,P)=G("glReadPixels");rp(0,0,W,H,0x1908,0x1401,b);FILE*f=fopen(n,"wb");fprintf(f,"P6\n%d %d\n255\n",W,H);for(int y=H-1;y>=0;y--)for(int x=0;x<W;x++)fwrite(b+(y*W+x)*4,1,3,f);fclose(f);} 
#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#define NS 400000
static unsigned smp[NS];static volatile int ns_;
static void ph(int g,siginfo_t*i,void*u){int n=__sync_fetch_and_add(&ns_,1);if(n<NS)smp[n]=((ucontext_t*)u)->uc_mcontext.arm_pc;}
static void prof(void){static int a=-2,b;if(a==-2){char*e=getenv("FM_PROF");a=e?atoi(e):-1;b=e&&strchr(e,',')?a+atoi(strchr(e,',')+1):0;}
 if(a<0)return;if(c_swap==a){struct sigaction s;memset(&s,0,sizeof s);s.sa_sigaction=ph;s.sa_flags=SA_SIGINFO|SA_RESTART;sigaction(SIGPROF,&s,0);struct itimerval t={{0,1000},{0,1000}};setitimer(ITIMER_PROF,&t,0);} 
 if(c_swap==b){struct itimerval t={{0,0},{0,0}};setitimer(ITIMER_PROF,&t,0);FILE*f=fopen("/tmp/prof.txt","w");int n=ns_<NS?ns_:NS;for(int i=0;i<n;i++){Dl_info d;if(smp[i]>=0x10000&&smp[i]<0xd00000)fprintf(f,"ra %x\n",smp[i]);else if(dladdr((void*)smp[i],&d)&&d.dli_fname)fprintf(f,"%s %x %s\n",d.dli_fname,smp[i]-(unsigned)d.dli_fbase,d.dli_sname?d.dli_sname:"?");else fprintf(f,"anon 0\n");}fclose(f);fprintf(stderr,"FM prof done %d\n",n);_exit(0);} }
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
static void script(void){static char*p;static int i;static char b[4096];if(!i){i=1;char*e=getenv("FM_SCRIPT");if(e){strncpy(b,e,4095);p=b;}}
 while(p&&*p){long at=strtol(p,0,10);if(at>c_swap)return;char*c=strchr(p,' ')+1;char*n=strchr(c,';');if(n)*n++=0;if(!strncmp(c,"shot ",5)){char f[200];snprintf(f,200,"/tmp/ra/%s.ppm",c+5);dump(f);}else if(!strcmp(c,"exit"))_exit(0);else{int k=socket(AF_INET,SOCK_DGRAM,0);struct sockaddr_in a={0};a.sin_family=AF_INET;a.sin_port=htons(55355);a.sin_addr.s_addr=inet_addr("127.0.0.1");sendto(k,c,strlen(c),0,(void*)&a,sizeof a);close(k);}p=n?n:"";}}
U eglSwapBuffers(P d,P s){c_swap++;prof();script();static int ev=-1;if(ev<0)ev=getenv("FM_EVERY")?atoi(getenv("FM_EVERY")):60;
 if(access("/tmp/fm.shot",F_OK)==0){char n[128]={0};FILE*f=fopen("/tmp/fm.shot","r");if(fgets(n,127,f)){n[strcspn(n,"\n")]=0;dump(n);}fclose(f);unlink("/tmp/fm.shot");}
 if(c_swap%ev==0){fprintf(stderr,"FM swap=%lu per-frame: draws=%.1f vtx=%.0f area=%.2fx sub=%.2f(%.0fpx) tex=%.2f(%.0fpx) prog=%.1f buf=%.1f(%.0fB) uni=%.1f clr=%.1f\n",c_swap,1.0*c_draw/ev,1.0*c_vtx/ev,c_area/ev,1.0*c_sub/ev,1.0*c_subpx/ev,1.0*c_tex/ev,1.0*c_texpx/ev,1.0*c_prog/ev,1.0*c_buf/ev,1.0*c_bufb/ev,1.0*c_uni/ev,1.0*c_clear/ev);c_draw=c_vtx=c_sub=c_subpx=c_tex=c_texpx=c_prog=c_buf=c_bufb=c_uni=c_clear=0;c_area=0;}
 U(*f)(P,P)=E("eglSwapBuffers");return f(d,s);} 
/* gl counters */
static U curprog; static int logd=-1; static float vbo_quad;
void glDrawArrays(U m,I a,I n){static void(*f)(U,I,I);if(!f)f=G("glDrawArrays");c_draw++;c_vtx+=n;unsigned fp_;asm("mov %0,r11":"=r"(fp_));if(logd<0)logd=getenv("FM_LOG")!=0;if(logd)fprintf(stderr,"D prog=%u mode=%u n=%d vp=%dx%d\n",curprog,m,n,vw,vh);{static int sk=-2;static unsigned long fr;static int idx;if(sk==-2)sk=getenv("FM_SKIP")?atoi(getenv("FM_SKIP")):-1;if(fr!=c_swap){fr=c_swap;idx=0;}if(++idx==sk)return;{static int bt=-1;if(bt<0)bt=getenv("FM_BT")!=0;if(bt&&c_swap==30&&idx<4){fprintf(stderr,"BT draw %d:",idx);unsigned*q=(unsigned*)fp_;for(int i=0;i<9&&(unsigned)q>0x1000;i++){fprintf(stderr," %x",q[1]);if(q[0]<=(unsigned)q)break;q=(unsigned*)q[0];}fprintf(stderr,"\n");}}}
 f(m,a,n);} 
void glViewport(I x,I y,I w,I h){static void(*f)(I,I,I,I);if(!f)f=G("glViewport");vw=w;vh=h;f(x,y,w,h);} 
void glUseProgram(U p){static void(*f)(U);if(!f)f=G("glUseProgram");c_prog++;curprog=p;f(p);} 
void glClear(U p){static void(*f)(U);if(!f)f=G("glClear");c_clear++;f(p);} 
void glTexSubImage2D(U t,I l,I x,I y,I w,I h,U a,U b,const void*p){static void(*f)(U,I,I,I,I,I,U,U,const void*);if(!f)f=G("glTexSubImage2D");c_sub++;c_subpx+=w*h;f(t,l,x,y,w,h,a,b,p);} 
void glTexImage2D(U t,I l,I i,I w,I h,I bo,U a,U b,const void*p){static void(*f)(U,I,I,I,I,I,U,U,const void*);if(!f)f=G("glTexImage2D");c_tex++;c_texpx+=w*h;if(logd>0)fprintf(stderr,"TexImage %dx%d fmt=%x type=%x p=%p\n",w,h,a,b,p);f(t,l,i,w,h,bo,a,b,p);} 
static float bd[4096];void glBufferData(U t,long s,const void*p,U u){static void(*f)(U,long,const void*,U);if(!f)f=G("glBufferData");c_buf++;c_bufb+=s;if(p&&s<16000)memcpy(bd,p,s);f(t,s,p,u);} 
static float bd[4096];static long bn;
void glVertexAttribPointer(U i,I sz,U t,unsigned char nn,I st,const void*p){static void(*f)(U,I,U,unsigned char,I,const void*);if(!f)f=G("glVertexAttribPointer");if(logd>0)fprintf(stderr,"  attr %u size=%d off=%p v=%.3f %.3f %.3f %.3f\n",i,sz,p,bd[((long)p)/4%4000],bd[((long)p)/4%4000+1],bd[((long)p)/4%4000+2],bd[((long)p)/4%4000+3]);f(i,sz,t,nn,st,p);} 
void glBindTexture(U t,U n){static void(*f)(U,U);if(!f)f=G("glBindTexture");if(logd>0)fprintf(stderr,"  bindtex %u\n",n);f(t,n);} 
void glEnable(U n){static void(*f)(U);if(!f)f=G("glEnable");if(logd>0)fprintf(stderr,"  enable %x\n",n);f(n);} 
void glDisable(U n){static void(*f)(U);if(!f)f=G("glDisable");if(logd>0)fprintf(stderr,"  disable %x\n",n);f(n);} 
void glUniformMatrix4fv(I l,I n,unsigned char t,const float*v){static void(*f)(I,I,unsigned char,const float*);if(!f)f=G("glUniformMatrix4fv");c_uni++;f(l,n,t,v);} 
static P gpd(U a,P b,P c){return eglGetDisplay(0);}
P eglGetProcAddress(const char*n){if(strstr(n,"GetPlatformDisplay"))return gpd;if(strstr(n,"PlatformWindowSurface")||strstr(n,"KHR_")||strstr(n,"Debug"))return 0;static P me;if(!me)me=dlopen("libmali.so.1",RTLD_NOW|RTLD_NOLOAD);P p=(me&&!strncmp(n,"gl",2)&&(strstr("glDrawArrays glViewport glUseProgram glClear glTexSubImage2D glTexImage2D glBufferData glUniformMatrix4fv glVertexAttribPointer glBindTexture glEnable glDisable ",n)))?dlsym(me,n):0;if(p)return p;P(*f)(const char*)=E("eglGetProcAddress");return f(n);} 
long snd_pcm_writei(P p,const void*b,unsigned long n){static long(*f)(P,const void*,unsigned long);if(!f)f=dlsym(RTLD_NEXT,"snd_pcm_writei");static struct timespec nx;struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 if(!nx.tv_sec||t.tv_sec-nx.tv_sec>1)nx=t;long ns=n*1000000000L/48000 ; nx.tv_nsec+=n*20833;while(nx.tv_nsec>=1000000000){nx.tv_nsec-=1000000000;nx.tv_sec++;}clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&nx,0);long r=f(p,b,n);return r;}
