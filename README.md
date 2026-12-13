# PatchAI

Async GitHub PR reviewer that catches hallucinated Python code
(packages, methods and arguments that do not exist).

## How it works
On every pull request, a GitHub Actions job reads the diff, sends
each changed Python file to Gemini, and posts a comment with
`file:line` and the reason. It keeps only findings that fall on
changed lines.

## Setup
1. Add a repository secret named `GEMINI_API_KEY`.
2. Copy `.github/workflows/review.yml` into your repo.
3. Open a pull request.

## Eval
See [eval/results.md](eval/results.md). Small hand-written cases,
not representative of real PRs.

## Not done yet
Inline comments on the diff, cost log, new (untracked) files,
other languages.
