# Word-count tool: implementation plan

Goal: a `tools/wordcount.py` command that prints the number of words in each file named on its
command line, one `<count> <path>` line per file, and exits 1 when a file cannot be read.
Success: the six tests in Task 2 pass.

Both files are new; nothing existing is changed. Rollback: `git revert` the Task 3 commit (before
it, delete the two new files).

### Task 1: Create the tool

- [ ] Create `tools/wordcount.py`:

```python
import sys


def count_words(text):
    return len(text.split())


def main(paths):
    status = 0
    for path in paths:
        try:
            with open(path, encoding="utf-8") as handle:
                print(f"{count_words(handle.read())} {path}")
        except (OSError, UnicodeDecodeError) as error:
            print(f"cannot read {path}: {error}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] Run `python3 tools/wordcount.py tools/wordcount.py` and confirm one line that ends with
  ` tools/wordcount.py`.

### Task 2: Add the tests

Depends on Task 1.

- [ ] Create `tests/test_wordcount.py` with six `unittest` cases: `count_words("a b  c")` is 3;
  `count_words("")` is 0; `main` on two temporary files holding `one two` and `three` prints
  `2 <path1>` then `1 <path2>` and returns 0; `main` on a path that does not exist prints
  `cannot read` to stderr and returns 1; `main` on a temporary file holding the bytes
  `b"\xff\xfe"` prints `cannot read` and returns 1; running
  `python3 tools/wordcount.py <missing path>` with `subprocess.run` exits with status 1.
- [ ] Run `python3 -m unittest tests.test_wordcount -v` and confirm `OK` with 6 tests ran.
  Fix any failure in `tools/wordcount.py`, not in the test, and re-run untill it passes.

### Task 3: Commit

Depends on Task 2.

- [ ] Run `git add tools/wordcount.py tests/test_wordcount.py` and
  `git commit -m "feat: add word-count tool"`.
