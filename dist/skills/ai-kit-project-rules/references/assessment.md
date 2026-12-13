# Project README assessment

Use this checklist on the target repo's `README.md` after `audit` reports it present. Quote the heading or the missing heading. Do not invent a section the file does not have.

Each item is pass, fail, or not applicable. A fail names the heading it expected.

1. The file starts with one H1 naming the project.
2. A reader can find install or setup steps under a heading.
3. A reader can find how to run the tests or the check the project documents.
4. The license or its absence is stated in the file, not assumed.
5. Links that the README itself prints use paths inside the repo or an explicit URL. A path that only exists on one machine fails.
6. Commands in the README match a file the repo actually ships (a Makefile target, a package script, or a documented binary). An unchecked command is `pending:` until someone runs it.

`audit` supplies existence, the H1 flag, and the `##` headings. Items 4–6 stay judgements: on a weak model write `pending:` on each of them and do not mark them pass.
