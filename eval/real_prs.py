import json
import re
import time
import urllib.request

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

MODEL = "gemini-3.5-flash-lite"
PROMPT = """Review this Python file. Report only bugs that will definitely
fail at runtime, such as methods, attributes or arguments that do not exist.
Ignore style. If you are not sure, report nothing.

"""
PRS = [
    ("keremss7/lingolay", 34),
    ("Kwabratseur/HeatMind", 128),
    ("kateryna-dotcom/citywash", 163),
    ("HIT-ReFreSH/PyMobileSuit", 39),
]
WINDOW = 2  # fix wali line se kitni line door tak "pakda" maanenge


class Finding(BaseModel):
    line: int
    reason: str


class Review(BaseModel):
    findings: list[Finding]


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "patch-ai"})
    return urllib.request.urlopen(request, timeout=30).read()


def old_lines(patch: str) -> set[int]:
    """Line numbers in the OLD file that the fix touched."""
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


load_dotenv()
client = genai.Client(
    http_options={"retry_options": {"attempts": 5, "initial_delay": 10}}
)
for repo, number in PRS:
    api = f"https://api.github.com/repos/{repo}/pulls/{number}"
    base = json.loads(get(api))["base"]["sha"]
    files = json.loads(get(api + "/files?per_page=100"))
    py = [f for f in files if f["filename"].endswith(".py") and "patch" in f]
    print(f"\n=== {repo} #{number} ({len(py)} python files) ===")
    for f in py[:3]:
        raw = f"https://raw.githubusercontent.com/{repo}/{base}/{f['filename']}"
        try:
            lines = get(raw).decode().splitlines()
        except Exception as error:
            print(f["filename"], "skipped:", error)
            continue
        if len(lines) > 600:
            print(f["filename"], "skipped: too long")
            continue
        code = "\n".join(f"{n}: {text}" for n, text in enumerate(lines, 1))
        response = client.models.generate_content(
            model=MODEL,
            contents=PROMPT + code,
            config={"response_mime_type": "application/json",
                    "response_schema": Review},
        )
        findings = Review.model_validate_json(response.text).findings
        fixed = old_lines(f["patch"])
        near = [x for x in findings
                if any(abs(x.line - t) <= WINDOW for t in fixed)]
        print(f["filename"], "| fix near lines", sorted(fixed)[:6])
        print("  CAUGHT" if near else "  MISSED",
              "| findings:", [(x.line, x.reason) for x in findings] or "none")
        time.sleep(15)
