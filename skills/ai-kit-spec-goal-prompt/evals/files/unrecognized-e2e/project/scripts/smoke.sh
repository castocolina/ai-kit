#!/bin/sh
# End-to-end check (eval fixture): run the real CLI on a sample and compare its output.
set -eu
printf 'one two three\n' > sample.txt
out=$(python3 tally.py sample.txt)
rm -f sample.txt
if [ "$out" = "3" ]; then
  echo "1 passed, 0 failed"
else
  echo "0 passed, 1 failed"
  exit 1
fi
