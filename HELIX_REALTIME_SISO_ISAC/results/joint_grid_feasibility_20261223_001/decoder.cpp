// NR BG1, Z=352, RV0, QPSK. Layered normalized min-sum, no prior payload.
#include <cmath>
#include <cstring>
#include <algorithm>
using namespace std;
constexpr int Z=352;
static int crc(const unsigned char* bits,int n,int poly){
 unsigned v=0;
 for(int i=0;i<n;i++){int t=(v>>23)^bits[i];v=((v<<1)&0xffffff)^(t?poly:0);}
 return v;
}
extern "C" void decode(const float* in,const short *bg,unsigned char *out,int *stats){
 unsigned char tb[21528],cb[7200];
 for(int c=0;c<3;c++){
  alignas(64) float L[68*Z]={},R[320][Z]={};
  for(int i=0;i<14578;i++){
   int p=i+704;
   if(p>=7200)p+=544;
   L[p]=in[c*14578+2*(i%7289)+i/7289];
  }
  fill(L+7200,L+7744,10000.f);
  for(int it=1;it<=10;it++){
   int edge=0;
   // Later rows have one unobserved private parity variable each.
   for(int row=0;row<23;row++){
    alignas(64) float q[20][Z],a[Z],b[Z]; alignas(64) int s[Z]={};
    fill(a,a+Z,1e8f);fill(b,b+Z,1e8f);
    int off[20],sh[20],d=0;
    for(int col=0;col<68;col++){
     int h=bg[row*68+col]; if(h<0)continue;
     h%=Z;off[d]=col*Z;sh[d]=h;float *p=L+col*Z;
     memcpy(q[d],p+h,(Z-h)*4);memcpy(q[d]+Z-h,p,h*4);
     for(int z=0;z<Z;z++){
      float v=q[d][z]-R[edge+d][z];q[d][z]=v;
      b[z]=min(b[z],max(a[z],abs(v)));a[z]=min(a[z],abs(v));s[z]^=(v<0);
     }
     d++;
    }
    for(int i=0;i<d;i++,edge++){
     for(int z=0;z<Z;z++){
      float v=q[i][z];float m=(a[z]==abs(v)?b[z]:a[z])*.75f;
      R[edge][z]=(s[z]^(v<0))?-m:m;q[i][z]=v+R[edge][z];
     }
     float* p=L+off[i];int h=sh[i];
     memcpy(p+h,q[i],(Z-h)*4);memcpy(p,q[i]+Z-h,h*4);
    }
   }
   for(int i=0;i<7200;i++)cb[i]=L[i]<0;
   stats[c]=crc(cb,7200,0x800063);stats[c+4]=it;
   if(!stats[c])break;
  }
  memcpy(tb+7176*c,cb,7176);
 }
 stats[3]=crc(tb,21528,0x864cfb);
 for(int j=0;j<2688;j++){
  unsigned char v=0;for(int i=0;i<8;i++)v=v*2+tb[j*8+i];out[j]=v;
 }
}
