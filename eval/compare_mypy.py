import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

PRS = [
    ("keremss7/lingolay", 34),
    ("Kwabratseur/HeatMind", 128),
    ("kateryna-dotcom/citywash", 163),
    ("HIT-ReFreSH/PyMobileSuit", 39),
    ("cylon56/ofac-naughtylist", 1),
    ("cecli-dev/cecli", 754),
    ("tl-its-umich-edu/equalify-iris-canvas", 9),
    ("mekkablue/Glyphs-Scripts", 557),
    ("cintiazago-shippo/work-assistant", 32),
    ("vladmandic/sdnext", 5205),
]
WINDOW = 2
WORK = Path("/tmp/patchai_cmp")
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}


def api(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "patch-ai"})
    return json.loads(urllib.request.urlopen(request, timeout=30).read())


def old_lines(patch: str) -> set[int]:
    touched: set[int] = set()
    old = 0
    for line in patch.splitlines():
        match = re.match(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@", line)
        if match:
            old = int(match.group(1))
        elif line.startswith("-"):
            touched.add(old)
            old += 1
        elif line.startswith("+"):
            touched.update({old - 1, old})
        else:
            old += 1
    return touched


def checkout(repo: str, sha: str) -> Path:
    folder = WORK / repo.replace("/", "__")
    if (folder / ".git").exists():
        return folder
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    try:
        for args in (["init", "-q"],
                     ["remote", "add", "origin", f"https://github.com/{repo}.git"],
                     ["fetch", "-q", "--depth", "1", "origin", sha],
                     ["checkout", "-q", "FETCH_HEAD"]):
            subprocess.run(["git", *args], cwd=folder, check=True,
                           capture_output=True, env=ENV, timeout=600)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return folder


def mypy_errors(folder: Path, path: str) -> list[tuple[int, str]]:
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--ignore-missing-imports",
         "--follow-imports=silent", "--no-incremental", "--no-error-summary",
         "--show-error-codes", path],
        cwd=folder, capture_output=True, text=True, timeout=300,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError((result.stdout + result.stderr).strip()[:150])
    errors = []
    for line in result.stdout.splitlines():
        match = re.match(r"^(.+?):(\d+): error: (.*)$", line)
        if match and match.group(1) == path:
            errors.append((int(match.group(2)), match.group(3)))
    return errors


total = hit = 0
for repo, number in PRS:
    info = api(f"https://api.github.com/repos/{repo}/pulls/{number}")
    files = api(f"https://api.github.com/repos/{repo}/pulls/{number}/files?per_page=100")
    changed = [f for f in files if f["filename"].endswith(".py") and "patch" in f
               and "test" not in f["filename"].lower()]
    print(f"\n=== {repo} #{number} ({len(changed)} source files) ===")
    if not changed:
        continue
    try:
        folder = checkout(repo, info["base"]["sha"])
    except Exception as error:
        print("  checkout failed:", str(error)[:100])
        continue
    for f in changed[:3]:
        fixed = old_lines(f["patch"])
        try:
            errors = mypy_errors(folder, f["filename"])
        except Exception as error:
            print(f["filename"], "| mypy failed:", error)
            continue
        near = [(n, m[:70]) for n, m in errors
                if any(abs(n - t) <= WINDOW for t in fixed)]
        total += 1
        hit += bool(near)
        print(f["filename"], "| all mypy errors in file:", len(errors))
        print("  MYPY CAUGHT" if near else "  MYPY MISSED", "| near fix:", near or "none")

print(f"\nSUMMARY: mypy flagged a line near the fix in {hit}/{total} files")
