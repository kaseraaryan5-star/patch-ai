# Eval results

| Case | Ruff (default) | mypy (default) |
|---|---|---|
| fake_package | No (only unused import) | Yes |
| fake_method | No | Yes |
| fake_argument | No | Yes |
| untyped_method | No | No |

Target for the LLM step: errors both tools miss, e.g. untyped_method.
