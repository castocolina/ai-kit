#!/bin/sh
# tally (eval fixture): print the number of words in a file.
set -eu
wc -w < "$1" | tr -d ' '
