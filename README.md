# PatchAI

Async GitHub PR reviewer (work in progress).

## What works now
Reviews uncommitted changes in tracked Python files and reports
likely runtime bugs on changed lines only.

    uv sync
    # add GEMINI_API_KEY to .env
    uv run python -m patch_ai.review_diff

Run it from the repository root.

## Eval
See [eval/results.md](eval/results.md). Small hand-written cases,
not representative of real PRs.

## Not done yet
GitHub webhook, posting PR comments, database, new (untracked) files.
