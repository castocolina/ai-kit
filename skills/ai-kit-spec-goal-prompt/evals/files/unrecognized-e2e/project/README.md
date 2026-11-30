# tally (eval fixture)

A tiny CLI that counts words. Its end-to-end check is `scripts/smoke.sh`: it starts the real CLI
on a sample file and compares the printed count. No Makefile, package.json, browser config or PTY
test exists, so goal-prompt's detector finds no e2e command here.
