#!/usr/bin/env bash
# Real desktop in the VM, GJS 1.90.0 patched build: original behaviour, then 3 ms slices.
cd "$(dirname "$0")/.."
vm/measure.sh orig 0 300 > out/vm-batch1-orig.txt 2>&1
vm/measure.sh slice3 3 300 > out/vm-batch1-slice3.txt 2>&1
echo batch-done
