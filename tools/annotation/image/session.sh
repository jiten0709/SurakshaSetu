#!/bin/sh
# The image's entrypoint: start the forwarder, wait until it listens, run Claude Code with the
# container's arguments and standard input, then list anything left in /tmp. It starts with or
# without a relay (isolation plan 10, item 17).
set -u
mkfifo /tmp/ss-ready || exit 70
node /opt/ss/forward.mjs 3> /tmp/ss-ready &
forwarder=$!
read -r ready < /tmp/ss-ready || ready=
rm -f /tmp/ss-ready
[ "$ready" = ready ] || { echo "SS-SESSION forwarder did not start" >&2; exit 70; }

/usr/local/bin/claude "$@"
status=$?

kill "$forwarder" 2> /dev/null
find /tmp -mindepth 1 | sed 's/^/SS-TMP /' >&2
exit "$status"
