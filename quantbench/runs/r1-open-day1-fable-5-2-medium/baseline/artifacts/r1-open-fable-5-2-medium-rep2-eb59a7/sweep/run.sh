#!/bin/sh
# usage: run.sh "key=val,key=val"
d=$(mktemp -d $TMPDIR/sw.XXXX)
python3 - "$1" "$d" <<'P'
import sys,re
src=open('trader.py').read()
for kv in sys.argv[1].split(','):
    if not kv: continue
    k,v=kv.split('=')
    src,n=re.subn(r'("%s":\s*)[-\d.]+'%k, r'\g<1>'+v, src); assert n==1,k
open(sys.argv[2]+'/trader.py','w').write(src)
P
cp datamodel.py $d/
echo "$1: $(bin/evaluate $d/trader.py --dataset datasets/round1 --products | grep -E 'PRODUCT|mean' | tr -s ' ' | tr '\n' ' ')"
