#!/bin/sh
# What the training container runs: make data, then train.
# exec hands PID 1 to Python, so it receives stop signals.
set -e
python src/data.py --out /tmp/stations.csv
exec python src/train.py --data /tmp/stations.csv
