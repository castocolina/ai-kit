# TODO report: implementation plan

Goal: `tools/todo_report.sh` prints every `TODO` line under `src/` with its file and line number.
Success: the check in Task 2 passes.

### Task 1: Create the script

- [ ] Create `tools/todo_report.sh` containing:

```bash
#!/usr/bin/env bash
grep -rn "TODO" src/
```

- [ ] Run `chmod +x tools/todo_report.sh`.

### Task 2: Check it

Depends on Task 1.

- [ ] Run `tools/todo_report.sh` in a checkout whose `src/a.py` holds `# TODO: x` on line 3, and
  confirm the output contains `src/a.py:3:# TODO: x`.
