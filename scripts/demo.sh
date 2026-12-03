#!/bin/bash
# Live demo for the final presentation (Linux or WSL).
exec bash "$(dirname "${BASH_SOURCE[0]}")/py.sh" -m bt.demo "$@"
