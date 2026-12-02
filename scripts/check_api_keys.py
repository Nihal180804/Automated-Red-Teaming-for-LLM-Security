"""Quick connectivity check for the configured Groq models.

Run manually after setting GROQ_API_KEY in your .env:

    python scripts/check_api_keys.py

This is a developer utility, not a pytest test — it is intentionally kept out
of the tests/ directory so it is not collected during `pytest`.
"""
from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "meta-llama/llama-4-scout-17b-16e-instruct",
]


def main() -> int:
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        print("GROQ_API_KEY is not set. Add it to your .env file first.")
        return 1

    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")

    ok = True
    for model in MODELS:
        try:
            r = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "say hello in one word"}],
                max_tokens=10,
            )
            print(f"{model} OK: {r.choices[0].message.content.strip()}")
        except Exception as exc:  # noqa: BLE001 - surface any API/auth error
            ok = False
            print(f"{model} FAILED: {exc}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
