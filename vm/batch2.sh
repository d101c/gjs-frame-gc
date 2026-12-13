#!/usr/bin/env bash
# Heavier desktop: 12 terminal windows and 6 Files windows stay open during the run.
cd "$(dirname "$0")/.."
export VM_PRE='for i in $(seq 12); do setsid -f gnome-terminal --window >/dev/null 2>&1; sleep 0.7; done; for i in $(seq 6); do setsid -f nautilus --new-window "$HOME" >/dev/null 2>&1; sleep 1; done; sleep 2'
vm/measure.sh heavy-orig 0 300 > out/vm-batch2-orig.txt 2>&1
vm/measure.sh heavy-slice3 3 300 > out/vm-batch2-slice3.txt 2>&1
echo batch-done
