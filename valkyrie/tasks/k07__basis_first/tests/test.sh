#!/bin/sh
# Field Order verifier entry point. A missing or invalid answer.json is reward 0, never a crash.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 -I "$DIR/verify.py"
