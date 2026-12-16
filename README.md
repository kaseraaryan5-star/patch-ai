# PatchAI

A GitHub Action that reviews pull requests for one narrow kind of bug:
code that calls an attribute or method that does not exist.

## 1. Problem Statement
Code written with AI help sometimes calls methods or attributes that do not
exist, for example `list.FirstOrDefault` or `defusedxml.ElementTree.Element`.
It reads fine in review and crashes at runtime. PatchAI tries to catch these
in the pull request, and to post only findings it can confirm itself.

## 2. Architecture Diagram
```mermaid
flowchart LR
    A["Pull request opened"] --> B["GitHub Actions job"]
    B --> C["git diff: changed Python files"]
    C --> D["Scanner: missing module attributes (no LLM)"]
    C --> E["Gemini: claims like owner.name does not exist"]
    E --> F["Verifier: ast, hasattr, repo modules"]
    D --> G["Confirmed findings"]
    F --> G
    G --> H["PR comment with file:line"]
```
The verifier drops every claim it cannot confirm, so the model's guesses
never reach the pull request.

## 3. Tech Stack
Python, uv, pytest, GitHub Actions, Gemini (google-genai), Pydantic, the
standard `ast` module. `src/patch_ai/webhook.py` is an early FastAPI webhook
prototype that is no longer used.

## 4. Installation and Setup
1. Add a repository secret named `GEMINI_API_KEY`.
2. Copy `.github/workflows/review.yml` and `src/patch_ai/` into your repo.
3. Open a pull request.

## 5. Working Demo
A pull request where the bot posted a verified finding
(`list` has no `first`), 14 seconds after the PR was opened:
https://github.com/kaseraaryan5-star/patch-ai/pull/3

![PatchAI comment on a pull request](docs/demo.png)

## 6. Testing Instructions
    uv sync
    uv run pytest -q

To re-run the evaluation, put `GEMINI_API_KEY` in a `.env` file and run
`uv run python eval/real_prs.py`. It calls the GitHub API without a token,
so it hits the 60 requests per hour limit after about two runs.

## 7. Evaluation Results
Details in [eval/results.md](eval/results.md). All samples are small.
- 15 hand-written cases: the LLM alone found 10 of 10 bugs, 0 false alarms.
- 5 real merged bug-fix PRs, studied while building the tool: 2 of 7 files caught.
- 5 real PRs chosen afterwards: 0 of 6 files caught (two large files skipped).
- False alarms on the fixed versions of all files: 0.
- mypy, run on the same files without dependencies installed, flagged a line
  near the fix in 2 of 14 files, and only one of those was the real bug.
  No measured edge over mypy.

## 8. Limitations
- It does not catch attribute errors on objects (`list.extend` on the wrong
  type, `ndarray.width`). Those need type inference.
- It does not catch logic bugs or bugs that depend on library versions.
- The scanner only knows a few libraries (defusedxml, requests) and some
  standard library modules, and it was built after studying one failing case.
- Sample sizes are tiny, so none of the numbers are statistically solid.

## 9. Future Improvements
- Feed mypy or pyright results to the verifier instead of re-implementing
  type inference.
- Evaluate on 20 to 30 unseen PRs before adding any feature.
- Talk to developers first. Billing and multi-repo support only make sense if
  people say the tool saves them time.

## Why I stopped
The verifier removed the false alarms, but the real bugs were mostly
attribute errors on objects, which are a type checker's job. I measured it,
compared it with mypy, and wrote the numbers down instead of polishing it.
