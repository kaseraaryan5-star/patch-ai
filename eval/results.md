# Eval results

| Case | Has bug | Ruff (default) | mypy (default) |
|---|---|---|---|
| fake_package | Yes | No (only unused import) | Yes |
| fake_method | Yes | No | Yes |
| fake_argument | Yes | No | Yes |
| untyped_method | Yes | No | No |
| dict_method | Yes | No | No |
| any_method | Yes | No | No |
| untyped_argument | Yes | No | No |
| ok_membership | No | No alarm | No alarm |
| ok_dict | No | No alarm | No alarm |
