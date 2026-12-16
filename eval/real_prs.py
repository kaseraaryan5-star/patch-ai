import json
import os
import re
import time
import urllib.request

from dotenv import load_dotenv
from google import genai

from patch_ai.verify import Claims, is_verified
from patch_ai.scan import scan

MODEL = os.environ.get("PATCHAI_MODEL", "gemini-3.5-flash-lite")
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

Do not report logic bugs, wrong argument counts, syntax, or style. CONTEXT
FILES are only there to help you. Use the line numbers of the TARGET FILE.
If you are not sure, report nothing.

"""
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
MAX_CONTEXT = 5
MAX_CHARS = 20000
MAX_LINES = 2000
MAX_BYTES = 300_000
IMPORT = re.compile(
    r"^\s*(?:from\s+(\.*)([\w.]*)\s+import\s+([\w, ]+)|import\s+([\w., ]+))",
    re.M,
)
cache: dict[str, str | None] = {}


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "patch-ai"})
    return urllib.request.urlopen(request, timeout=30).read()


def api(url: str):
    return json.loads(get(url))


def fetch(repo: str, ref: str, path: str) -> str | None:
    url = f"https://raw.githubusercontent.com/{repo}/{ref}/{urllib.request.quote(path)}"
    if url not in cache:
        try:
            data = get(url)
            cache[url] = data.decode() if len(data) <= MAX_BYTES else None
        except Exception:
            cache[url] = None
    return cache[url]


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


def wanted_modules(path: str, source: str) -> list[tuple[str, str]]:
    folder = path.rsplit("/", 1)[0] if "/" in path else ""
    wanted = []
    for dots, mod, imported, plain in IMPORT.findall(source):
        if plain:
            for item in plain.split(","):
                if item.strip():
                    wanted.append(("abs", item.strip().split(" ")[0]))
        elif dots:
            base = folder
            for _ in range(len(dots) - 1):
                base = base.rsplit("/", 1)[0] if "/" in base else ""
            if mod:
                wanted.append(("rel", f"{base}/{mod.replace('.', '/')}".strip("/")))
            else:
                for item in imported.split(","):
                    if item.strip():
                        name = item.strip().split(" ")[0]
                        wanted.append(("rel", f"{base}/{name}".strip("/")))
        else:
            wanted.append(("abs", mod))
            for item in imported.split(","):
                if item.strip():
                    wanted.append(("abs", f"{mod}.{item.strip().split(' ')[0]}"))
    return wanted


def pick_context(path: str, source: str, paths: list[str]) -> list[str]:
    chosen: list[str] = []
    for kind, name in wanted_modules(path, source):
        rel = name.replace(".", "/") if kind == "abs" else name
        for candidate in paths:
            hit = (
                candidate in (f"{rel}.py", f"{rel}/__init__.py")
                or candidate.endswith(f"/{rel}.py")
                or candidate.endswith(f"/{rel}/__init__.py")
            )
            if hit and candidate != path and "test" not in candidate.lower():
                if candidate not in chosen:
                    chosen.append(candidate)
    return chosen[:MAX_CONTEXT]


def modules_for(repo: str, ref: str, paths: list[str]):
    def find(owner: str) -> list[str]:
        stem = owner.replace(".", "/")
        found = [p for p in paths
                 if p in (f"{stem}.py", f"{stem}/__init__.py")
                 or p.endswith((f"/{stem}.py", f"/{stem}/__init__.py"))]
        sources = [fetch(repo, ref, p) for p in found]
        return [s for s in sources if s is not None] if None not in sources else []
    return find


def ask(client, source: str, context: list[tuple[str, str]]):
    parts = [f"### CONTEXT FILE: {p}\n{c}" for p, c in context]
    numbered = "\n".join(f"{n}: {t}" for n, t in enumerate(source.splitlines(), 1))
    contents = PROMPT + "\n\n".join(parts) + f"\n\n### TARGET FILE\n{numbered}"
    response = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config={"response_mime_type": "application/json",
                "response_schema": Claims},
    )
    time.sleep(15)
    return Claims.model_validate_json(response.text).claims


def combined(client, source, context, paths):
    found = scan(source, paths)
    seen = {(c.line, c.name) for c in found}
    ai = ask(client, source, context)
    return found + [c for c in ai if (c.line, c.name) not in seen]


load_dotenv()
client = genai.Client(
    http_options={"retry_options": {"attempts": 5, "initial_delay": 10}}
)
print("model:", MODEL)
caught = total = false_alarms = dropped = 0
for repo, number in PRS:
    info = api(f"https://api.github.com/repos/{repo}/pulls/{number}")
    base, merged = info["base"]["sha"], info["merge_commit_sha"]
    tree = api(f"https://api.github.com/repos/{repo}/git/trees/{base}?recursive=1")
    paths = [t["path"] for t in tree["tree"] if t["path"].endswith(".py")]
    files = api(f"https://api.github.com/repos/{repo}/pulls/{number}/files?per_page=100")
    changed = [f for f in files if f["filename"].endswith(".py")
               and "patch" in f and "test" not in f["filename"].lower()]
    print(f"\n=== {repo} #{number} ({len(changed)} source files) ===")
    for f in changed[:3]:
        old_source = fetch(repo, base, f["filename"])
        if old_source is None or len(old_source.splitlines()) > MAX_LINES:
            print(f["filename"], "skipped: unreadable or too long")
            continue
        context = []
        for p in pick_context(f["filename"], old_source, paths):
            text = fetch(repo, base, p)
            if text is not None:
                context.append((p, text[:MAX_CHARS]))
        claims = combined(client, old_source, context, paths)
        find = modules_for(repo, base, paths)
        good = [c for c in claims if is_verified(c, old_source, find, paths)]
        fixed = old_lines(f["patch"])
        near = [c for c in good if any(abs(c.line - t) <= WINDOW for t in fixed)]
        total += 1
        caught += bool(near)
        dropped += len(claims) - len(good)
        print(f["filename"], "| claims:", len(claims), "| verified:", len(good))
        print("  CAUGHT" if near else "  MISSED",
              "| fix near lines", sorted(fixed)[:4],
              "| verified:", [(c.line, c.owner, c.name) for c in good] or "none")
        if len(claims) > len(good):
            print("  dropped (not verified):",
                  [(c.line, c.owner, c.name) for c in claims if c not in good])
        new_source = fetch(repo, merged, f["filename"])
        if new_source is None:
            print("  fixed version skipped")
            continue
        find_new = modules_for(repo, merged, paths)
        after = [c for c in combined(client, new_source, context, paths)
                 if is_verified(c, new_source, find_new, paths)]
        false_alarms += len(after)
        print("  fixed version, false alarms:",
              [(c.line, c.owner, c.name) for c in after] or "none")

print(f"\nSUMMARY: caught {caught}/{total} | claims dropped by verifier {dropped}"
      f" | false alarms on fixed files {false_alarms}")
