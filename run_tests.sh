#!/usr/bin/env bash
# Set up a local virtual environment (first run only) and run the test suite.
#
#   ./run_tests.sh            # unit tests (~5 s after setup)
#   ./run_tests.sh --quick    # tests + quick smoke runs of the experiments (~1-2 min)
#   ./run_tests.sh -k lp      # extra arguments go to pytest, e.g. only tests matching "lp"
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
VENV=.venv

if [ ! -x "$VENV/bin/python" ]; then
    echo "==> Creating virtual environment in $VENV"
    "$PY" -m venv "$VENV"
fi
# Reinstall when the dependency list changes.
if [ ! -f "$VENV/.installed" ] || [ requirements.txt -nt "$VENV/.installed" ]; then
    echo "==> Installing dependencies"
    "$VENV/bin/python" -m pip install --quiet --upgrade pip
    "$VENV/bin/python" -m pip install --quiet -r requirements.txt
    touch "$VENV/.installed"
fi

QUICK=0
ARGS=()
for a in "$@"; do
    if [ "$a" = "--quick" ]; then QUICK=1; else ARGS+=("$a"); fi
done

echo "==> Running tests"
"$VENV/bin/python" -m pytest -q ${ARGS[@]+"${ARGS[@]}"}

if [ "$QUICK" = 1 ]; then
    # Quick modes print a summary and never overwrite the CSVs or figures in results/.
    echo "==> Smoke run: LP vs greedy on a few CNAM and planted graphs"
    "$VENV/bin/python" experiments/benchmark_lp.py --quick
    echo "==> Smoke run: scaling sweep"
    "$VENV/bin/python" experiments/scaling.py --quick
fi

echo "==> All done"
