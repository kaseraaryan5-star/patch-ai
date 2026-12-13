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
