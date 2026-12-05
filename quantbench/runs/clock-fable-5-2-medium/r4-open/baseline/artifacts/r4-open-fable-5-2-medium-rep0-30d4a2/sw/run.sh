#!/bin/sh
# usage: run.sh name 'python dict'
mkdir -p sw/$1
sed "s|^_C = {}  #CFG|_C = $2|" trader.py > sw/$1/trader.py
echo "$1 $2 $(bin/evaluate sw/$1/trader.py --dataset datasets/round4 --day 1 --day 2 --day 3 2>&1 | grep -E '^ +[123] |mean' | awk '{printf "%s %s | ", $2,$3}')"
