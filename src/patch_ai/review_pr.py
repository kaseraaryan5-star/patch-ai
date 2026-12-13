import json
import os
import subprocess
import urllib.request
from pathlib import Path

from google import genai

from patch_ai.changed_lines import changed_lines
from patch_ai.review_diff import MODEL, PROMPT, Review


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


def main() -> None:
    base, head = os.environ["BASE_SHA"], os.environ["HEAD_SHA"]
    diff = subprocess.run(
        ["git", "diff", "-U0", "--no-ext-diff", "--src-prefix=a/",
         "--dst-prefix=b/", f"{base}...{head}", "--", "*.py"],
        capture_output=True, text=True, check=True,
    ).stdout
    files = changed_lines(diff)

    client = genai.Client(
        http_options={"retry_options": {"attempts": 5, "initial_delay": 10}}
    )
    problems = []
    for path, changed in files.items():
        lines = Path(path).read_text().splitlines()
        code = "\n".join(f"{n}: {text}" for n, text in enumerate(lines, 1))
        response = client.models.generate_content(
            model=MODEL,
            contents=f"{PROMPT}Changed lines: {sorted(changed)}\n\n{code}",
            config={"response_mime_type": "application/json",
                    "response_schema": Review},
        )
        for f in Review.model_validate_json(response.text).findings:
            if f.line in changed:
                problems.append(f"- `{path}:{f.line}` {f.reason}")

    if problems:
        body = "### PatchAI found likely bugs\n\n" + "\n".join(problems)
    else:
        body = "### PatchAI\n\nNo definite bugs found on the changed lines."
    print(body)
    post_comment(os.environ["REPO"], os.environ["PR_NUMBER"], body)


if __name__ == "__main__":
    main()
