# PatchAI

A GitHub Action that reviews pull requests for one narrow kind of bug:
code that calls an attribute or method that does not exist.

## How it works
On every pull request the job reads the changed Python files and:
1. scans for missing attributes on a few trusted libraries
   (currently defusedxml and requests) and some standard library modules,
   with no LLM involved;
2. asks Gemini for claims such as "list has no FirstOrDefault", then
   checks each claim itself (ast, hasattr, the repo's own modules) and
   drops anything it cannot confirm.
Only confirmed findings are posted, with file:line.

## Setup
1. Add a repository secret named `GEMINI_API_KEY`.
2. Copy `.github/workflows/review.yml` and `src/patch_ai/` into your repo.
3. Open a pull request.

## Results
Details in [eval/results.md](eval/results.md).
- 15 small hand-written cases: LLM alone found 10 of 10 bugs, 0 false alarms.
- 4 real merged bug-fix PRs, studied while building the tool: 2 of 7 files caught.
- 5 real PRs chosen afterwards: 0 of 6 files caught.
- False alarms on the fixed versions of all files: 0.

## What it does not catch
- Attribute errors on objects (list.extend on a wrong type, ndarray.width)
- Logic bugs
- Bugs that depend on library versions or on other files
Free type checkers such as mypy and pyright cover part of this ground.
mypy (without dependencies installed) flagged a line near the fix in 2 of 14 of the same files, and only one of those was the real bug. Neither tool caught the bugs in the 5 unseen PRs. No measured edge over mypy.

## Why I stopped
The verifier removes false alarms, but the bugs in real PRs were mostly
object attribute errors, which need type inference. That is a type
checker's job, so I stopped here and wrote down the numbers.
