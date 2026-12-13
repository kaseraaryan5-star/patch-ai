import re

HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def changed_lines(diff: str) -> dict[str, set[int]]:
    """Read `git diff -U0` output and return new line numbers per file."""
    result: dict[str, set[int]] = {}
    path = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif path and (match := HUNK.match(line)):
            start = int(match.group(1))
            count = int(match.group(2) or 1)
            if count:
                result.setdefault(path, set()).update(range(start, start + count))
    return result
