#!/bin/zsh
f=v_$RANDOM$RANDOM.py
sed "s|^_C = .*#CFG|_C = $1  #CFG|" trader.py > $f
r=$(bin/evaluate $f --dataset datasets/round3 --products | grep -E "^ +[012] |PRODUCT_(33|487|0445|58|64)" | awk "{printf \"%s %s %s %s | \", \$1,\$2,\$3,\$4}")
echo "$1 => $r"
rm $f
