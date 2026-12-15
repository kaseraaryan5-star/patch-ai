import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

from google import genai

from patch_ai.changed_lines import changed_lines
from patch_ai.scan import scan
from patch_ai.verify import Claims, is_verified

MODEL = os.environ.get("PATCHAI_MODEL", "gemini-3.5-flash-lite")
MAX_LINES = 2000
PROMPT = """You check Python code for one kind of bug only: a call that uses an
attribute or method that does not exist. Report a claim only when you can
name both the OWNER and the missing NAME.

kind="builtin": the owner is a Python builtin type or a standard library one
(list, dict, str, set, tuple, int, float, bytes, bool, datetime.datetime,
datetime.date, datetime.timedelta, pathlib.Path, or a module such as os, json,
time, math, re). Example: owner="list", name="FirstOrDefault".
kind="module": the owner is a module of this repo, written as its file name
without .py, for example owner="office_store", name="postpones_between".

kind="library": the owner is a third-party module, written as its full
import path (only defusedxml or requests modules), for example
owner="defusedxml.ElementTree", name="Element".

Do not report logic bugs, wrong argument counts, syntax, or style.
If you are not sure, report nothing.

"""


def post_comment(repo: str, number: str, body: str) -> None:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues/{number}/comments",
        data=json.dumps({"body": body}).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    urllib.request.urlopen(request, timeout=30)


def repo_paths() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "*.py"], capture_output=True, text=True, check=True
    ).stdout
    return out.splitlines()


def make_finder(paths: list[str]):
    def find(owner: str) -> list[str]:
        stem = owner.replace(".", "/")
        found = [
            p for p in paths
            if p in (f"{stem}.py", f"{stem}/__init__.py")
            or p.endswith((f"/{stem}.py", f"/{stem}/__init__.py"))
        ]
        sources = []
        for p in found:
            try:
                sources.append(Path(p).read_text())
            except (OSError, UnicodeDecodeError):
                return []
        return sources

    return find


def main() -> None:
    base, head = os.environ["BASE_SHA"], os.environ["HEAD_SHA"]
    diff = subprocess.run(
        ["git", "diff", "-U0", "--no-ext-diff", "--src-prefix=a/",
         "--dst-prefix=b/", f"{base}...{head}", "--", "*.py"],
        capture_output=True, text=True, check=True,
    ).stdout
    files = changed_lines(diff)
    paths = repo_paths()
    find = make_finder(paths)

    client = genai.Client(
        http_options={"retry_options": {"attempts": 5, "initial_delay": 10}}
    )
    problems = []
    for path, changed in files.items():
        try:
            source = Path(path).read_text()
        except (OSError, UnicodeDecodeError):
            continue
        if len(source.splitlines()) > MAX_LINES:
            print(path, "skipped: too long")
            continue
        code = "\n".join(
            f"{n}: {text}" for n, text in enumerate(source.splitlines(), 1)
        )
        response = client.models.generate_content(
            model=MODEL,
            contents=f"{PROMPT}### TARGET FILE\n{code}",
            config={"response_mime_type": "application/json",
                    "response_schema": Claims},
        )
        found = scan(source, paths)
        seen = {(c.line, c.name) for c in found}
        ai = Claims.model_validate_json(response.text).claims
        for c in found + [c for c in ai if (c.line, c.name) not in seen]:
            if c.line in changed and is_verified(c, source, find, paths):
                problems.append(
                    f"- `{path}:{c.line}` `{c.owner}` has no `{c.name}`. "
                    f"{c.reason}"
                )
        time.sleep(4)

    if problems:
        body = "### PatchAI found likely bugs (verified)\n\n" + "\n".join(problems)
    else:
        body = "### PatchAI\n\nNo verified missing attributes on the changed lines."
    print(body)
    post_comment(os.environ["REPO"], os.environ["PR_NUMBER"], body)


if __name__ == "__main__":
    main()