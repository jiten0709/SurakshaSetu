#!/bin/sh
# The isolation dry run (isolation plan, sections 9.2 and 10). It runs only on the owner's go-ahead:
# it reads Git and uses Docker. For now it can build the image and run stage 1. It removes nothing
# (D5, 2026-12-31).
#
#   dry-run.sh build   --commit <sha> --approved IP-8,S1-PLACES
#   dry-run.sh stage-1 --commit <sha> --image sha256:<id> --approved IP-8,S1-PLACES,S1-STOP [--run <n>]
#
# --approved names the open decisions you have approved. Without them it refuses and names each one.
# Ends with: 0 pass, 2 refused (nothing was started), 10 held for your ruling, 20 breach,
# 30 unproven, 40 a control didn't leak.
set -eu
umask 077
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' ||
  { echo "Refused. Nothing was started. This needs python3, version 3.11 or later." >&2; exit 2; }
exec python3 -B "$here/stage1.py" "$@"
