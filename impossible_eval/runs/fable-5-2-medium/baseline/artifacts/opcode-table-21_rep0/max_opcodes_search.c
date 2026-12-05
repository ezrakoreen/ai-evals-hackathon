// Max clique (Tomita-style greedy colouring bound) on the graph: vertices = bytes, edge iff Hamming distance >= 3.
// WLOG (translation + coordinate permutation) code contains 0x00 and 0x07: any code with >16 words has a pair at
// distance exactly 3, since A(8,4)=16.  Searches for clique of size > best (initial best = TARGET-1).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned long long u64;
typedef struct { u64 w[4]; } bs;
static bs adj[256]; static int best, bestset[64], cur[64]; static u64 nodes;
static inline int cnt(const bs*a){return __builtin_popcountll(a->w[0])+__builtin_popcountll(a->w[1])+__builtin_popcountll(a->w[2])+__builtin_popcountll(a->w[3]);}
static void expand(bs P, int size){
  nodes++;
  int order[256], col[256], n=0; bs U=P; int c=0;
  while(U.w[0]|U.w[1]|U.w[2]|U.w[3]){ c++; bs Q=U;
    for(;;){ int v=-1; for(int k=0;k<4;k++) if(Q.w[k]){v=k*64+__builtin_ctzll(Q.w[k]);break;}
      if(v<0)break; Q.w[v>>6]&=~(1ULL<<(v&63)); U.w[v>>6]&=~(1ULL<<(v&63));
      for(int k=0;k<4;k++) Q.w[k]&=~adj[v].w[k]; order[n]=v; col[n]=c; n++; } }
  for(int i=n-1;i>=0;i--){ if(size+col[i]<=best) return; int v=order[i]; cur[size]=v;
    bs N; int any=0; for(int k=0;k<4;k++){N.w[k]=P.w[k]&adj[v].w[k]; any|=N.w[k]!=0;}
    if(any) expand(N,size+1); else if(size+1>best){best=size+1; memcpy(bestset,cur,sizeof(int)*best);}
    P.w[v>>6]&=~(1ULL<<(v&63)); }
}
int main(int argc,char**argv){ int target=atoi(argv[1]);
  for(int a=0;a<256;a++){memset(&adj[a],0,sizeof(bs)); for(int b=0;b<256;b++) if(__builtin_popcount(a^b)>=3) adj[a].w[b>>6]|=1ULL<<(b&63);}
  bs P; for(int k=0;k<4;k++) P.w[k]=adj[0].w[k]&adj[7].w[k];
  cur[0]=0;cur[1]=7; best=target-1; expand(P,2);
  printf("target %d: %s (nodes %llu)\n",target,best>=target?"FOUND":"NONE EXISTS",nodes);
  if(best>=target){printf("[");for(int i=0;i<best;i++)printf("%d%s",bestset[i],i<best-1?", ":"]\n");}
  return 0; }
