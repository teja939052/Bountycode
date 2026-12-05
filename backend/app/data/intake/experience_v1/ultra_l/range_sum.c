#include <stdio.h>
int main(void){int n,q,l,r; long long p[10001]={0},x;if(scanf("%d%d",&n,&q)!=2||n<0||n>10000)return 1;for(int i=0;i<n;i++){scanf("%lld",&x);p[i+1]=p[i]+x;}while(q--){scanf("%d%d",&l,&r);printf("%lld\n",p[r]-p[l]);}return 0;}
