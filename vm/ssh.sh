#!/usr/bin/env bash
# ssh into the test VM (/data/vm-test/gjs-gc, started with its start.sh) as "tester", session bus set.
exec ssh -i /data/vm-test/keys/id_vm -p 2224 -o IdentitiesOnly=yes -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5 tester@127.0.0.1 \
  "export XDG_RUNTIME_DIR=/run/user/\$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/\$(id -u)/bus; $*"
