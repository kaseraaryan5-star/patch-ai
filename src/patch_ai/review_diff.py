import subprocess
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

from patch_ai.changed_lines import changed_lines

MODEL = "gemini-3.5-flash-lite"
PROMPT = """Review this Python file. Report only bugs on the changed lines that
will definitely fail. Ignore style. If you are not sure, report nothing.

"""


class Finding(BaseModel):
    line: int
    reason: str


class Review(BaseModel):
    findings: list[Finding]


def main() -> None:
    load_dotenv()
    diff = subprocess.run(
        ["git", "diff", "-U0", "--no-ext-diff", "--src-prefix=a/",
         "--dst-prefix=b/", "HEAD", "--", "*.py"],
        capture_output=True, text=True, check=True,
    ).stdout
    files = changed_lines(diff)
    if not files:
        print("No Python changes")
        return

    client = genai.Client(
        http_options={"retry_options": {"attempts": 5, "initial_delay": 10}}
    )
    for path, changed in files.items():
        lines = Path(path).read_text().splitlines()
        code = "\n".join(f"{n}: {text}" for n, text in enumerate(lines, 1))
        response = client.models.generate_content(
            model=MODEL,
            contents=f"{PROMPT}Changed lines: {sorted(changed)}\n\n{code}",
            config={"response_mime_type": "application/json",
                    "response_schema": Review},
        )
        findings = Review.model_validate_json(response.text).findings
        found = [f for f in findings if f.line in changed]
        for f in found:
            print(f"{path}:{f.line}  {f.reason}")
        if not found:
            print(f"{path}: OK")


if __name__ == "__main__":
    main()
