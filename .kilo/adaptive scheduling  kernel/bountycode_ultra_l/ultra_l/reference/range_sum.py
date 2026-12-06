import sys
it=iter(map(int,sys.stdin.read().split()));n,q=next(it),next(it);p=[0]
for _ in range(n):p.append(p[-1]+next(it))
for _ in range(q):l,r=next(it),next(it);print(p[r]-p[l])
