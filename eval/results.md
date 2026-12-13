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
