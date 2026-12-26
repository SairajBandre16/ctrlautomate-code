from typing import Literal

from ollama import chat
from pydantic import BaseModel


class Triage(BaseModel):
    category: Literal["disk", "network", "auth", "other"]
    summary: str


error = "smtplib.SMTPAuthenticationError: (535, b'5.7.8 Username and Password not accepted')"
response = chat(
    model="qwen3:1.7b",
    messages=[{"role": "user", "content": f"Classify this error as JSON.\n\n{error}"}],
    format=Triage.model_json_schema(),
    think=False,
    options={"temperature": 0},
)
triage = Triage.model_validate_json(response.message.content)
print(triage.category, "|", triage.summary)
