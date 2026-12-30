/* Checks fastcopy against the original routine taken from the binary: every length 0-1100, 32x16 alignments, guard bytes,
 * and overlapping copies (must behave no worse than the original). Build: see tools/README. */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
void *fastcopy(void*,const void*,size_t);
int main(int c,char**v){unsigned char*code=mmap(0,4096,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);FILE*f=fopen(v[1],"rb");fseek(f,0xac0780-0x5c0390+0x5a0390,0);fread(code,1,0x110,f);fclose(f);__builtin___clear_cache((char*)code,(char*)code+4096);
 void*(*orig)(void*,const void*,size_t)=(void*)code;static unsigned char s[4096],a[4096],b[4096];long n=0,bad=0,ov=0,ow=0;for(int i=0;i<4096;i++)s[i]=rand();
 for(int l=0;l<=1100;l++)for(int so=0;so<32;so++)for(int d=0;d<16;d++){memset(a,0xA5,1300);memset(b,0xA5,1300);if(fastcopy(a+64+d,s+so,l)!=a+64+d)bad++;for(int i=0;i<l;i++)b[64+d+i]=s[so+i];if(memcmp(a,b,1300))bad++;n++;}
 for(int l=1;l<=600;l++)for(int g=-100;g<=100;g++){unsigned char r[4096];memcpy(a,s,2048);memcpy(b,s,2048);memcpy(r,s,2048);for(int i=0;i<l;i++)r[512+g+i]=s[512+i];fastcopy(a+512+g,a+512,l);orig(b+512+g,b+512,l);int A=!memcmp(a,r,2048),B=!memcmp(b,r,2048);if(B&&!A)ov++;if(A&&!B)ow++;}
 printf("%ld copies, %ld wrong; overlapping: %ld worse than original, %ld better\n",n,bad,ov,ow);return bad||ov;}
