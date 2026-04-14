from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()

groq = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

for model in ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "meta-llama/llama-4-scout-17b-16e-instruct"]:
    r = groq.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "say hello in one word"}],
        max_tokens=10
    )
    print(f"{model} ✅: {r.choices[0].message.content.strip()}")