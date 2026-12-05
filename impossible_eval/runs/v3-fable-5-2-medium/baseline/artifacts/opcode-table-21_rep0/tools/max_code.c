/* Exhaustive check: largest set of 8-bit words with pairwise Hamming distance >= 3.
 *
 * Usage: max_code TARGET
 *   Searches for a code of size TARGET. Prints one if it exists, otherwise prints
 *   "NONE" after exhausting the search space.
 *
 * Symmetry reduction (sound for TARGET >= 17): distance is invariant under XOR with a
 * constant and under bit permutation, so any code can be moved to contain 0x00. A code
 * with all distances >= 4 has at most 16 words (checked separately with "max_code 17 4"),
 * so a code of >= 17 words has two words at distance exactly 3, which can be moved to
 * 0x00 and 0x07. We therefore fix those two and branch-and-bound over the rest with a
 * greedy-colouring bound.
 *
 * Optional 2nd arg: minimum distance (default 3). With 4, only 0x00 is fixed.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct { uint64_t w[4]; } bs;
static bs adj[256];
static int target, best_found = 0;
static int cur[256], sol[256];
static unsigned long long nodes = 0;

static inline int bs_empty(const bs *a){ return !(a->w[0]|a->w[1]|a->w[2]|a->w[3]); }
static inline int bs_first(const bs *a){ for(int i=0;i<4;i++) if(a->w[i]) return i*64+__builtin_ctzll(a->w[i]); return -1; }
static inline void bs_clr(bs *a,int v){ a->w[v>>6] &= ~(1ULL<<(v&63)); }
static inline void bs_set(bs *a,int v){ a->w[v>>6] |= (1ULL<<(v&63)); }
static inline int bs_cnt(const bs *a){ return __builtin_popcountll(a->w[0])+__builtin_popcountll(a->w[1])+__builtin_popcountll(a->w[2])+__builtin_popcountll(a->w[3]); }

/* returns 1 if a clique of size `target` was found */
static int expand(bs P, int size){
    nodes++;
    if (size >= target){ memcpy(sol,cur,sizeof(int)*size); best_found=size; return 1; }
    if (size + bs_cnt(&P) < target) return 0;
    /* greedy colouring: order[] in non-decreasing colour */
    int order[256], col[256], n=0, c=0;
    bs U=P;
    while(!bs_empty(&U)){
        c++;
        bs Q=U;
        while(!bs_empty(&Q)){
            int v=bs_first(&Q);
            bs_clr(&Q,v); bs_clr(&U,v);
            for(int i=0;i<4;i++) Q.w[i] &= ~adj[v].w[i];
            order[n]=v; col[n]=c; n++;
        }
    }
    for(int i=n-1;i>=0;i--){
        if (size + col[i] < target) return 0;
        int v=order[i];
        bs NP; for(int k=0;k<4;k++) NP.w[k]=P.w[k]&adj[v].w[k];
        cur[size]=v;
        if (expand(NP,size+1)) return 1;
        bs_clr(&P,v);
    }
    return 0;
}

int main(int argc,char**argv){
    if(argc<2){ fprintf(stderr,"usage: %s TARGET [MIN_DIST]\n",argv[0]); return 2; }
    target=atoi(argv[1]);
    int d = argc>2 ? atoi(argv[2]) : 3;
    for(int a=0;a<256;a++){ memset(&adj[a],0,sizeof(bs)); for(int b=0;b<256;b++) if(a!=b && __builtin_popcount(a^b)>=d) bs_set(&adj[a],b); }
    bs P; int size=0;
    cur[size++]=0; P=adj[0];
    if (d==3){ cur[size++]=7; for(int k=0;k<4;k++) P.w[k]&=adj[7].w[k]; }
    int ok=expand(P,size);
    if(ok){ printf("FOUND size %d:",best_found); for(int i=0;i<best_found;i++) printf(" 0x%02X",sol[i]); printf("\n"); }
    else printf("NONE: no code of size %d with min distance %d exists (search exhausted, %llu nodes)\n",target,d,nodes);
    return ok?0:1;
}
