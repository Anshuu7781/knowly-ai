import os
from config import GEMINI_MODEL


class GeminiNotConfiguredError(RuntimeError):
    pass


def generate(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise GeminiNotConfiguredError("Add GEMINI_API_KEY to a .env file to enable AI answers.")
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return response.text.strip()
    except Exception as exc:
        raise RuntimeError(f"Gemini could not generate an answer: {exc}") from exc
