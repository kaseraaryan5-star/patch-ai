# Eval results

LLM: gemini-3.5-flash-lite, one run, 9 small single-file cases.

| Case | Has bug | Ruff (default) | mypy (default) | LLM |
|---|---|---|---|---|
| fake_package | Yes | No (only unused import) | Yes | Yes |
| fake_method | Yes | No | Yes | Yes |
| fake_argument | Yes | No | Yes | Yes |
| untyped_method | Yes | No | No | Yes |
| dict_method | Yes | No | No | Yes |
| any_method | Yes | No | No | Yes |
| untyped_argument | Yes | No | No | Yes |
| ok_membership | No | No alarm | No alarm | No alarm |
| ok_dict | No | No alarm | No alarm | No alarm |

## Harder cases (same model, one run)

| Case | Has bug | Ruff | mypy | LLM |
|---|---|---|---|---|
| hard_store | Yes | No | No | Yes |
| hard_sort | Yes | No | No | Yes |
| hard_date | Yes | No (only timezone warning) | No | Yes |
| hard_ok_batch | No | No alarm | No alarm | No alarm |
| hard_ok_bits | No | No alarm | No alarm | No alarm |
| hard_ok_fetch | No | No alarm | No alarm | No alarm |

Total: 15 cases. LLM 10/10 bugs, 0/5 false alarms. mypy 3/10.
Small hand-written files, so not representative of real PRs.

## Real PRs (4 merged bug-fix PRs, old version of each changed source file)

Model: gemini-3.5-flash-lite, one run, one file at a time, no cross-file context.
Test files excluded.

| PR | File | Result |
|---|---|---|
| HIT-ReFreSH/PyMobileSuit #39 | SuitBuildUtils.py | Caught (plus 2 speculative findings) |
| HIT-ReFreSH/PyMobileSuit #39 | Linq.py | Missed (logic bug) |
| kateryna-dotcom/citywash #163 | status_report.py | Missed (str has no strftime) |
| keremss7/lingolay #34 | pipeline.py | Missed (bug is in another file) |
| Kwabratseur/HeatMind #128 | __init__.py | Missed (module shadowing across files) |

1 of 5 source files caught. 3 of the 4 misses involve more than one file
or a module name clash, which a single-file review cannot see.
Next: add cross-file context and measure false alarms on fixed files.

## Real PRs, second run (cross-file context + model "certain" flag)

Same 4 PRs. 6 source files (test files excluded). One run.

Caught 1/6. Eigh false alarms on the fixed versions of the files.
The model's own "certain" flag was not reliable: of 8 "certain" findings
on the old files, 1 was the real bug. Adding context did not raise recall.

Next: verify each claim against the repo (ast / hasattr) and only post
verified claims.

## Real PRs, third run (claims verified by script, not trusted from model)

Same 4 PRs, 6 source files, one run. Model only makes a claim
(owner + missing name); a script checks it with hasattr / ast.

Caught 1/6. False alarms on fixed files: 0 (was 8 before the verifier).
The verifier dropped 3 unverified claims (citywash office_store).
Recall did not change: the misses are logic bugs or module shadowing,
which this claim format does not cover.
