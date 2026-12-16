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

## Real PRs, fourth run (5 PRs, 7 source files, two models)

Same verifier. Only the model changed.

| Model | Caught | Claims dropped | False alarms on fixed files |
|---|---|---|---|
| gemini-3.5-flash-lite | 1/7 | 4 | 0 |
| gemini-3.8-flash | 1/7 | 2 | 0 |

Larger model made fewer wrong claims (citywash 3 -> 1) and one correct claim
that the verifier could not check (lingolay: pipeline.translator is an
instance attribute). On ofac (defusedxml.ElementTree has no Element) both
runs made 0 claims although 3.8-flash finds it with an open prompt, so the
strict claim format hides third-party library errors.

Next: add a "library" claim kind and verify instance attributes.

## library rule added (gemini-3.5-flash-lite, 2 runs)
Caught 0/7 and 1/7, false alarms on fixed files 0.
The library check has unit tests but has not fired on a real PR yet.

## scanner added (gemini-3.5-flash-lite)
Caught 2/7, false alarms on fixed files 0, claims dropped 6.
ofac-naughtylist is caught by the scanner without the LLM.
Note: the scanner was built after studying this case, so it is not a fair
test of new code. Fresh PRs are needed for that.

## Real PRs: seen vs unseen (gemini-3.5-flash-lite, verifier + scanner)

Seen (the tool was built while studying these): 7 source files, caught 2.
Unseen (5 PRs chosen afterwards): 6 source files, caught 0. Two large
files were skipped as too long.
False alarms on the fixed versions of all files: 0.

The 6 unseen bugs were attribute errors on objects (list, ndarray, class
instances). The model made no claims on them, and the scanner and verifier
only handle builtins, a few stdlib modules and repo modules.
Catching object attribute errors needs type inference, a type checker's job.

## mypy comparison (same 10 PRs, old versions of the changed files)
mypy (no dependencies installed, --ignore-missing-imports) flagged a line
near the fix in 2 of 14 files. One of those is a real hit
(list has no attribute FirstOrDefault, also caught by PatchAI). The other
is an unrelated annotation error. mypy missed the defusedxml case that the
scanner catches, but the scanner was built after studying that case.
On the 5 unseen PRs neither tool caught the bug.
Conclusion: no measured edge over mypy on these cases.
