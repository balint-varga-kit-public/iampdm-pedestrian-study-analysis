#!/usr/bin/env bash
# Runs split, analyse and road-check.   Usage: ./run_all.sh [--data-root DIR]
set -euo pipefail
cd "$(dirname "$0")"
python3 -m iampdm_study all "$@"
