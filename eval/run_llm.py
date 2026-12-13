import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

MODEL = "gemini-3.5-flash-lite"
PROMPT = """Review this Python code. Report only bugs that will definitely fail,
such as packages, methods or arguments that do not exist.
Ignore style. If you are not sure, report nothing.

"""


class Finding(BaseModel):
    line: int
    reason: str


class Review(BaseModel):
    findings: list[Finding]


load_dotenv()
client = genai.Client(http_options={"retry_options": {"attempts": 5, "initial_delay": 10}})

for path in sorted(Path("eval/cases").glob("*.py")):
    lines = path.read_text().splitlines()
    code = "\n".join(f"{n}: {line}" for n, line in enumerate(lines, 1))
    response = client.models.generate_content(
        model=MODEL,
        contents=PROMPT + code,  # filename nahi bhejte, warna jawab leak hoga
        config={
            "response_mime_type": "application/json",
            "response_schema": Review,
        },
    )
    review = Review.model_validate_json(response.text)
    print(path.name, [(f.line, f.reason) for f in review.findings] or "OK")
    time.sleep(15)  # free tier ki per-minute limit ke liye