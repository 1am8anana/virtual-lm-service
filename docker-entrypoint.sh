#!/bin/sh
set -e
owner=$(stat -c %u /app/data)
group=$(stat -c %g /app/data)
exec setpriv --reuid="$owner" --regid="$group" --clear-groups "$@"
