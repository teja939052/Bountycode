#include <iostream>
#include <vector>
int main(){int n,q;std::cin>>n>>q;std::vector<long long> p(n+1);for(int i=0;i<n;i++){long long x;std::cin>>x;p[i+1]=p[i]+x;}while(q--){int l,r;std::cin>>l>>r;std::cout<<p[r]-p[l]<<'\n';}}
