#!/bin/sh
set -e
OUT=results/rev/$1; mkdir -p $OUT; cp results/paired_cases.csv $OUT/
if [ -n "$2" ]; then export F2_TRAIN=$2; fi
export F2_DRAWS=10000
F2_RESULTS=$OUT python temporal.py
F2_RESULTS=$OUT python review_contrasts.py
F2_RESULTS=$OUT PYTHONIOENCODING=utf8 python colab/analiz.py results/rev/_A > $OUT/_analiz.log
echo DONE $1
