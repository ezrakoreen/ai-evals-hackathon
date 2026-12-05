#!/bin/zsh
# usage: sweep.sh '<python dict>' -> runs variant
sed "s|^_C = .*#CFG|_C = $1  #CFG|" trader.py > v_$$.py
echo "CFG $1"
bin/evaluate v_$$.py --dataset datasets/round3 --products | grep -E "^ +[012] |PRODUCT_(33|48|93|54|64|95)"
rm v_$$.py
